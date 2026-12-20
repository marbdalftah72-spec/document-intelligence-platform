"""Typed errors for the Document Intelligence Platform."""
class DocumentIntelligenceError(Exception):
    """Base error."""
class ValidationError(DocumentIntelligenceError):
    """Input failed validation."""
    def __init__(self, message, field=None):
        super().__init__(message); self.field = field
class NotFoundError(DocumentIntelligenceError):
    """Requested resource does not exist."""
class ConflictError(DocumentIntelligenceError):
    """Operation conflicts with current state."""
class UnsupportedFormatError(DocumentIntelligenceError):
    """Document format is not supported."""
class WorkflowError(DocumentIntelligenceError):
    """Invalid workflow transition or operation."""
class PersistenceError(DocumentIntelligenceError):
    """Storage read/write failure."""
class ConfigurationError(DocumentIntelligenceError):
    """Invalid platform configuration."""
