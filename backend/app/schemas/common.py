"""
Common schemas used across the application.
"""

from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field

class ErrorResponse(BaseModel):
    """
    Standard error response.
    """
    status: str = Field("error", description="Response status")
    message: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Detailed error information")
    code: Optional[str] = Field(None, description="Error code")