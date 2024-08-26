from src.utils import DotDict


class ImapFolder:
    INBOX = "INBOX"
    DRAFTS = "Drafts"
    SENT = "Sent"
    JUNK = "Junk"
    TRASH = "Trash"
    OMNI = "Omni"


MailBoxes = DotDict({k: v for k, v in ImapFolder.__dict__.items() if "__" not in k})


class FlagEmail:
    SEEN = "\\Seen"
    ANSWERED = "\\Answered"
    FLAGGED = "\\Flagged"
    DELETED = "\\Deleted"
    DRAFT = "\\Draft"


class EmailInfo:
    def __init__(
            self,
            sender: str = None,
            to: [{}] = None,
            cc: [{}] = "",
            bcc: [{}] = "",
            subject: str = None,
            content: str = None,
            attachment_files: [str] = None
    ):
        self.sender = sender
        self.to = to
        self.cc = cc
        self.bcc = bcc
        self.subject = subject
        self.content = content
        self.attachment_files = attachment_files
        self.attachment_names = [file.split("/")[-1] for file in attachment_files] if attachment_files else None

    @property
    def data(self):
        return self.__dict__

    @property
    def info_normally(self):
        return f"{self.to},{self.subject},{self.content}"
