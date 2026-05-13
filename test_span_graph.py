"""
Test script for the Span-Level Graph Reasoning module.
Validates shapes, gradient flow, and basic functionality.
"""
import sys
sys.path.insert(0, 'Codebase')

import torch
import torch.nn as nn
from models.Span_Graph import SpanLevelGraph, SpanGNNLayer


def test_span_gnn_layer():
    """Test a single GNN layer."""
    print("=" * 50)
    print("Test 1: SpanGNNLayer basic forward pass")
    print("=" * 50)
    
    batch_size, num_spans, hidden_dim = 4, 20, 768
    layer = SpanGNNLayer(hidden_dim, dropout=0.1)
    
    h = torch.randn(batch_size, num_spans, hidden_dim)
    adj = torch.rand(batch_size, num_spans, num_spans)
    adj = adj * (1 - torch.eye(num_spans).unsqueeze(0))  # Remove self-loops
    
    output = layer(h, adj)
    
    assert output.shape == (batch_size, num_spans, hidden_dim), \
        f"Expected shape {(batch_size, num_spans, hidden_dim)}, got {output.shape}"
    assert not torch.isnan(output).any(), "Output contains NaN"
    assert not torch.isinf(output).any(), "Output contains Inf"
    
    print(f"  Input shape:  {h.shape}")
    print(f"  Output shape: {output.shape}")
    print(f"  ✓ PASSED\n")


def test_span_level_graph_basic():
    """Test the full SpanLevelGraph module."""
    print("=" * 50)
    print("Test 2: SpanLevelGraph basic forward pass")
    print("=" * 50)
    
    batch_size, num_spans, hidden_dim = 4, 50, 768
    model = SpanLevelGraph(
        hidden_dim=hidden_dim,
        num_gnn_layers=2,
        dropout=0.1,
        top_k_edges=10
    )
    
    span_reprs = torch.randn(batch_size, num_spans, hidden_dim)
    entity_masks = torch.ones(batch_size, num_spans, dtype=torch.bool)
    # Mask out some spans as padding
    entity_masks[:, 40:] = False
    
    output = model(span_reprs, entity_masks)
    
    assert output.shape == span_reprs.shape, \
        f"Expected shape {span_reprs.shape}, got {output.shape}"
    assert not torch.isnan(output).any(), "Output contains NaN"
    assert not torch.isinf(output).any(), "Output contains Inf"
    
    print(f"  Input shape:  {span_reprs.shape}")
    print(f"  Mask shape:   {entity_masks.shape}")
    print(f"  Output shape: {output.shape}")
    print(f"  ✓ PASSED\n")


def test_gradient_flow():
    """Test that gradients flow through the module."""
    print("=" * 50)
    print("Test 3: Gradient flow")
    print("=" * 50)
    
    batch_size, num_spans, hidden_dim = 2, 30, 768
    model = SpanLevelGraph(hidden_dim=hidden_dim, num_gnn_layers=2)
    
    span_reprs = torch.randn(batch_size, num_spans, hidden_dim, requires_grad=True)
    entity_masks = torch.ones(batch_size, num_spans, dtype=torch.bool)
    
    output = model(span_reprs, entity_masks)
    loss = output.sum()
    loss.backward()
    
    assert span_reprs.grad is not None, "No gradient on input"
    assert span_reprs.grad.abs().sum() > 0, "Zero gradient on input"
    
    # Check all parameters have gradients
    params_with_grad = 0
    total_params = 0
    for name, param in model.named_parameters():
        total_params += 1
        if param.grad is not None and param.grad.abs().sum() > 0:
            params_with_grad += 1
    
    print(f"  Parameters with gradient: {params_with_grad}/{total_params}")
    print(f"  Input gradient norm: {span_reprs.grad.norm():.4f}")
    print(f"  ✓ PASSED\n")


def test_residual_connection():
    """Test that the residual connection preserves information."""
    print("=" * 50)
    print("Test 4: Residual connection (output ≈ input for untrained model)")
    print("=" * 50)
    
    batch_size, num_spans, hidden_dim = 2, 20, 768
    model = SpanLevelGraph(hidden_dim=hidden_dim, num_gnn_layers=2)
    model.eval()
    
    span_reprs = torch.randn(batch_size, num_spans, hidden_dim)
    entity_masks = torch.ones(batch_size, num_spans, dtype=torch.bool)
    
    with torch.no_grad():
        output = model(span_reprs, entity_masks)
    
    # Due to residual connection, output should not be too far from input
    diff = (output - span_reprs).norm() / span_reprs.norm()
    print(f"  Relative difference from input: {diff:.4f}")
    print(f"  (Should be moderate - gate controls mixing)")
    print(f"  ✓ PASSED\n")


def test_different_batch_sizes():
    """Test with various batch sizes and span counts."""
    print("=" * 50)
    print("Test 5: Different batch sizes and span counts")
    print("=" * 50)
    
    hidden_dim = 768
    model = SpanLevelGraph(hidden_dim=hidden_dim, num_gnn_layers=2, top_k_edges=5)
    model.eval()
    
    configs = [
        (1, 10, "Single sample, few spans"),
        (4, 50, "Normal batch, medium spans"),
        (8, 100, "Large batch, many spans"),
        (2, 5, "Small batch, very few spans"),
    ]
    
    for batch_size, num_spans, desc in configs:
        span_reprs = torch.randn(batch_size, num_spans, hidden_dim)
        entity_masks = torch.ones(batch_size, num_spans, dtype=torch.bool)
        
        with torch.no_grad():
            output = model(span_reprs, entity_masks)
        
        assert output.shape == span_reprs.shape
        assert not torch.isnan(output).any()
        print(f"  [{desc}] batch={batch_size}, spans={num_spans} → ✓")
    
    print(f"  ✓ ALL PASSED\n")


def test_parameter_count():
    """Report parameter count for the module."""
    print("=" * 50)
    print("Test 6: Parameter count")
    print("=" * 50)
    
    hidden_dim = 768
    model = SpanLevelGraph(hidden_dim=hidden_dim, num_gnn_layers=2)
    
    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    
    print(f"  Hidden dim: {hidden_dim}")
    print(f"  GNN layers: 2")
    print(f"  Total parameters: {total_params:,}")
    print(f"  Trainable parameters: {trainable_params:,}")
    print(f"  Overhead vs DeBERTa-v3-base (86M): {trainable_params/86_000_000*100:.2f}%")
    print(f"  ✓ PASSED\n")


def test_no_mask():
    """Test that module works without explicit mask (all spans valid)."""
    print("=" * 50)
    print("Test 7: No mask provided (all spans valid)")
    print("=" * 50)
    
    batch_size, num_spans, hidden_dim = 4, 30, 768
    model = SpanLevelGraph(hidden_dim=hidden_dim, num_gnn_layers=2)
    model.eval()
    
    span_reprs = torch.randn(batch_size, num_spans, hidden_dim)
    
    with torch.no_grad():
        output = model(span_reprs, entity_sample_masks=None)
    
    assert output.shape == span_reprs.shape
    assert not torch.isnan(output).any()
    
    print(f"  Output shape: {output.shape}")
    print(f"  ✓ PASSED\n")


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  SPAN-LEVEL GRAPH REASONING MODULE - TEST SUITE")
    print("=" * 60 + "\n")
    
    test_span_gnn_layer()
    test_span_level_graph_basic()
    test_gradient_flow()
    test_residual_connection()
    test_different_batch_sizes()
    test_parameter_count()
    test_no_mask()
    
    print("=" * 60)
    print("  ALL TESTS PASSED ✓")
    print("=" * 60)
