
class ApplicationError(Exception):
    """Base class for application-level errors."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class SessionNotFoundError(ApplicationError):
    """Session does not exist or is not accessible."""

    def __init__(self):
        super().__init__("Session not found")


class SessionAlreadyArchivedError(ApplicationError):
    """Session is already archived."""

    def __init__(self):
        super().__init__("Session is already archived")


class SessionNotArchivedError(ApplicationError):
    """Session is not archived."""

    def __init__(self):
        super().__init__("Session is not archived")



class IngestionError(ApplicationError):
    message = "Document ingestion failed"

class FileTooLarge(IngestionError):
    pass

class NoFilesProvidedError(IngestionError):
    message = "No files were provided"


class TooManyFilesError(IngestionError):
    def __init__(self, limit: int):
        self.limit = limit
        super().__init__(f"At most {limit} files can be uploaded per request")


class NoValidFilesError(IngestionError):
    def __init__(self, rejected: list):
        # Plain dicts, so the response is JSON-serializable
        self.rejected = [r.model_dump() if hasattr(r, "model_dump") else r for r in rejected]
        self.extra = {"rejected": self.rejected}
        super().__init__("None of the uploaded files could be accepted")


class IngestionJobAlreadyRunningError(IngestionError):
    message = "An ingestion job is already running for this session"


class IngestionJobNotFoundError(IngestionError):
    message = "Ingestion job not found"


# class SessionArchivedError(IngestionError):
#     message = "Archived sessions cannot accept new documents"


class DocumentsNotReadyError(IngestionError):
    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(f"Documents are not ready: {reason}")

class SessionArchivedError(ApplicationError):          # generic now: no longer an IngestionError
    message = "This session is archived. Restore it before making changes"

class ChatError(ApplicationError):
    message = "Chat request failed"

class ChatBusyError(ChatError):
    message = "The previous message in this session is still being answered"

class ChatTimeoutError(ChatError):
    message = "The assistant took too long to answer. Please try again"

class ChatFailedError(ChatError):
    message = "The assistant could not produce an answer. Please try again"

class ReportError(ApplicationError):
    message = "Report request failed"

class ReportAlreadyRunningError(ReportError):
    message = "A report is already being generated for this session"

class ReportNotFoundError(ReportError):
    message = "Report not found"

class ReportNotReadyError(ReportError):
    message = "The report is not finished yet"
