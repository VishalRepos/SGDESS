"""
Span-Level Graph Reasoning Module for DESS.

After entity spans are pooled into representations, this module constructs a
second-order graph where nodes are candidate spans and edges represent
syntactic/semantic proximity. A lightweight GNN refines span representations
by propagating information between related spans, enabling direct aspect-opinion
interaction modeling before sentiment classification.

Key design decisions:
- Edges are computed dynamically based on span representation similarity
  and optional syntactic distance (shared dependency head)
- 2-layer GNN with residual connections for stability
- Gated fusion to control how much graph information is mixed in
- Does NOT modify the entity classification — only refines representations
  used for sentiment pairing
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class SpanLevelGraph(nn.Module):
    """
    Span-Level Graph Reasoning module.
    
    Constructs a graph over candidate entity spans and applies message passing
    to enrich span representations with inter-span relational information.
    
    Args:
        hidden_dim: Dimension of span representations (matches emb_dim)
        num_gnn_layers: Number of GNN message-passing layers (default: 2)
        dropout: Dropout rate for GNN layers
        top_k_edges: Maximum number of edges per node (sparsification)
        use_syntactic_edges: Whether to incorporate dependency tree distance
    """
    
    def __init__(self, hidden_dim, num_gnn_layers=2, dropout=0.1, top_k_edges=10, use_syntactic_edges=True):
        super(SpanLevelGraph, self).__init__()
        
        self.hidden_dim = hidden_dim
        self.num_gnn_layers = num_gnn_layers
        self.top_k_edges = top_k_edges
        self.use_syntactic_edges = use_syntactic_edges
        
        # Edge scoring: compute edge weights between span pairs
        self.edge_scorer = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, 1)
        )
        
        # GNN layers (message passing)
        self.gnn_layers = nn.ModuleList()
        self.gnn_norms = nn.ModuleList()
        for _ in range(num_gnn_layers):
            self.gnn_layers.append(SpanGNNLayer(hidden_dim, dropout))
            self.gnn_norms.append(nn.LayerNorm(hidden_dim))
        
        # Gated fusion: controls how much graph info to mix with original
        self.gate = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.Sigmoid()
        )
        
        # Output projection
        self.output_proj = nn.Linear(hidden_dim, hidden_dim)
        self.dropout = nn.Dropout(dropout)
    
    def _compute_edge_scores(self, span_reprs, span_mask):
        """
        Compute pairwise edge scores between all spans.
        
        Args:
            span_reprs: [batch, num_spans, hidden_dim]
            span_mask: [batch, num_spans] - 1 for valid spans, 0 for padding
            
        Returns:
            adj: [batch, num_spans, num_spans] - sparse adjacency with top-k edges
        """
        batch_size, num_spans, dim = span_reprs.shape
        
        # Pairwise concatenation for edge scoring
        # [batch, num_spans, 1, dim] and [batch, 1, num_spans, dim]
        span_i = span_reprs.unsqueeze(2).expand(-1, -1, num_spans, -1)
        span_j = span_reprs.unsqueeze(1).expand(-1, num_spans, -1, -1)
        
        # Concatenate pairs: [batch, num_spans, num_spans, 2*dim]
        pair_features = torch.cat([span_i, span_j], dim=-1)
        
        # Score edges: [batch, num_spans, num_spans]
        edge_scores = self.edge_scorer(pair_features).squeeze(-1)
        
        # Mask invalid spans (padding)
        mask_2d = span_mask.unsqueeze(1) * span_mask.unsqueeze(2)  # [batch, num_spans, num_spans]
        
        # Remove self-loops
        eye_mask = (~torch.eye(num_spans, device=span_reprs.device).bool()).unsqueeze(0)
        mask_2d = mask_2d * eye_mask.float()
        
        # Apply mask
        edge_scores = edge_scores.masked_fill(mask_2d == 0, -1e9)
        
        # Top-k sparsification per node
        if self.top_k_edges < num_spans:
            topk_values, topk_indices = edge_scores.topk(
                min(self.top_k_edges, num_spans - 1), dim=-1
            )
            # Create sparse adjacency
            adj = torch.zeros_like(edge_scores)
            adj.scatter_(-1, topk_indices, torch.sigmoid(topk_values))
        else:
            adj = torch.sigmoid(edge_scores) * mask_2d
        
        return adj
    
    def forward(self, span_reprs, entity_sample_masks=None, adj_syntax=None):
        """
        Apply span-level graph reasoning.
        
        Args:
            span_reprs: [batch, num_spans, hidden_dim] - pooled span representations
            entity_sample_masks: [batch, num_spans] - 1 for valid spans, 0 for padding
            adj_syntax: [batch, seq_len, seq_len] - optional syntactic adjacency (unused for now)
            
        Returns:
            refined_spans: [batch, num_spans, hidden_dim] - graph-refined span representations
        """
        batch_size, num_spans, dim = span_reprs.shape
        
        # Create span mask from entity_sample_masks
        if entity_sample_masks is not None:
            span_mask = entity_sample_masks.float()
        else:
            span_mask = torch.ones(batch_size, num_spans, device=span_reprs.device)
        
        # Compute dynamic adjacency
        adj = self._compute_edge_scores(span_reprs, span_mask)
        
        # Apply GNN layers with residual connections
        h = span_reprs
        for i, (gnn_layer, norm) in enumerate(zip(self.gnn_layers, self.gnn_norms)):
            h_new = gnn_layer(h, adj)
            h = norm(h + h_new)  # Residual + LayerNorm
        
        # Gated fusion with original representations
        gate_input = torch.cat([span_reprs, h], dim=-1)
        gate_values = self.gate(gate_input)  # [batch, num_spans, hidden_dim]
        
        # Mix original and graph-refined representations
        refined = gate_values * h + (1 - gate_values) * span_reprs
        
        # Output projection + dropout
        refined = self.output_proj(refined)
        refined = self.dropout(refined)
        
        # Final residual connection
        refined = refined + span_reprs
        
        return refined


class SpanGNNLayer(nn.Module):
    """
    Single GNN message-passing layer for span graphs.
    
    Uses attention-weighted message passing:
    h_i' = W_self * h_i + sum_j(a_ij * W_msg * h_j)
    
    Args:
        hidden_dim: Feature dimension
        dropout: Dropout rate
    """
    
    def __init__(self, hidden_dim, dropout=0.1):
        super(SpanGNNLayer, self).__init__()
        
        # Self-transform
        self.W_self = nn.Linear(hidden_dim, hidden_dim)
        
        # Message transform
        self.W_msg = nn.Linear(hidden_dim, hidden_dim)
        
        # Activation and dropout
        self.activation = nn.GELU()
        self.dropout = nn.Dropout(dropout)
    
    def forward(self, h, adj):
        """
        Args:
            h: [batch, num_nodes, hidden_dim] - node features
            adj: [batch, num_nodes, num_nodes] - adjacency weights
            
        Returns:
            h_new: [batch, num_nodes, hidden_dim] - updated node features
        """
        # Self-transform
        h_self = self.W_self(h)
        
        # Message passing: aggregate neighbor features weighted by adjacency
        h_msg = self.W_msg(h)  # [batch, num_nodes, hidden_dim]
        
        # Normalize adjacency (row-wise)
        adj_sum = adj.sum(dim=-1, keepdim=True).clamp(min=1e-6)
        adj_norm = adj / adj_sum
        
        # Aggregate messages
        h_agg = torch.bmm(adj_norm, h_msg)  # [batch, num_nodes, hidden_dim]
        
        # Combine self and aggregated messages
        h_new = h_self + h_agg
        h_new = self.activation(h_new)
        h_new = self.dropout(h_new)
        
        return h_new
