"""
Monitoring utilities for the agent platform.
"""
import time
from typing import Dict, List, Any, Optional, Callable, Union
from functools import wraps
import asyncio
import json
from contextlib import contextmanager

from prometheus_client import Counter, Histogram, Gauge
from app.core.logging import get_logger

logger = get_logger(__name__)

# Define metrics
AGENT_REQUESTS = Counter(
    'agent_requests_total', 
    'Total agent requests',
    ['agent_id', 'status']
)

AGENT_PROCESSING_TIME = Histogram(
    'agent_processing_seconds', 
    'Agent processing time in seconds',
    ['agent_id', 'streaming'],
    buckets=(0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0)
)

AGENT_CONFIDENCE = Histogram(
    'agent_confidence', 
    'Agent confidence scores',
    ['agent_id'],
    buckets=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
)

ACTIVE_SESSIONS = Gauge(
    'active_sessions', 
    'Number of active sessions',
    ['agent_id']
)

TOOL_CALLS = Counter(
    'tool_calls_total', 
    'Total tool calls',
    ['tool_name', 'status']
)

TOOL_PROCESSING_TIME = Histogram(
    'tool_processing_seconds', 
    'Tool processing time in seconds',
    ['tool_name'],
    buckets=(0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0)
)

RAG_RETRIEVALS = Counter(
    'rag_retrievals_total', 
    'Total RAG retrievals',
    ['collection', 'status']
)

RAG_PROCESSING_TIME = Histogram(
    'rag_processing_seconds', 
    'RAG processing time in seconds',
    ['collection', 'use_hybrid'],
    buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0)
)

CACHE_OPERATIONS = Counter(
    'cache_operations_total', 
    'Cache operations',
    ['operation', 'status']
)

@contextmanager
def timer(metric: Histogram, labels: Dict[str, str]):
    """
    Context manager for timing operations and recording to Prometheus.
    
    Args:
        metric: Prometheus Histogram to record to
        labels: Labels for the metric
    """
    start_time = time.time()
    try:
        yield
    finally:
        duration = time.time() - start_time
        metric.labels(**labels).observe(duration)

def instrument_method(method_type: str, metric_labels: Optional[Dict[str, str]] = None):
    """
    Decorator for instrumenting methods with metrics.
    
    Args:
        method_type: Type of method ('agent', 'tool', 'rag')
        metric_labels: Additional labels for metrics
    """
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            labels = metric_labels or {}
            
            # Get appropriate metrics based on method type
            if method_type == 'agent':
                counter = AGENT_REQUESTS
                timer_metric = AGENT_PROCESSING_TIME
                
                # Extract agent_id from instance or kwargs
                agent_id = kwargs.get('agent_id', 'unknown')
                if not agent_id and len(args) > 0 and hasattr(args[0], 'agent_id'):
                    agent_id = args[0].agent_id
                    
                labels['agent_id'] = agent_id
                labels['streaming'] = 'false'
                
            elif method_type == 'tool':
                counter = TOOL_CALLS
                timer_metric = TOOL_PROCESSING_TIME
                
                # Extract tool_name
                tool_name = kwargs.get('tool_name', func.__name__)
                labels['tool_name'] = tool_name
                
            elif method_type == 'rag':
                counter = RAG_RETRIEVALS
                timer_metric = RAG_PROCESSING_TIME
                
                # Extract collection
                collection = kwargs.get('collection', 'default')
                use_hybrid = kwargs.get('use_hybrid', True)
                
                labels['collection'] = collection
                labels['use_hybrid'] = str(use_hybrid).lower()
                
            else:
                # Default fallback
                counter = AGENT_REQUESTS
                timer_metric = AGENT_PROCESSING_TIME
                labels = {'agent_id': 'unknown', 'status': 'unknown'}
            
            # Execute with monitoring
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                counter.labels(**{**labels, 'status': 'success'}).inc()
                
                # Record confidence if available
                if method_type == 'agent' and isinstance(result, dict) and 'metadata' in result:
                    confidence = result.get('metadata', {}).get('confidence')
                    if confidence is not None:
                        AGENT_CONFIDENCE.labels(agent_id=labels['agent_id']).observe(confidence)
                
                return result
                
            except Exception as e:
                counter.labels(**{**labels, 'status': 'error'}).inc()
                raise
                
            finally:
                duration = time.time() - start_time
                timer_metric.labels(**labels).observe(duration)
                
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            labels = metric_labels or {}
            
            # Similar logic for synchronous functions
            # (Implementation similar to async version)
            
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                # Record metrics
                return result
            except Exception as e:
                # Record error metrics
                raise
            finally:
                duration = time.time() - start_time
                # Record timing metrics
                
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
            
    return decorator