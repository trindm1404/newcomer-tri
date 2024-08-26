import email
import imaplib
import json
import logging
import smtplib
import typing
import uuid
from abc import ABC, abstractmethod
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from time import strftime, localtime

from src.obj.email_info import ImapFolder, FlagEmail, EmailInfo, MailBoxes

_logger = logging.getLogger("pythonConfig")
__TIMEOUT__ = 120
__SMTP_NAME__ = "[SMTP]"
__IMAP_NAME__ = "[IMAP]"


class MailServer(ABC):

    def __init__(self, username, password, host, port):
        # Main property,
        # use it connect to server
        #
        self._username = username
        self._password = password
        self.email = self._username
        self._user = self.email.split("@")[0]

        # Main property server,
        # use it to server settings
        #
        self._host = host
        self._port = port

    @abstractmethod
    def connect(self):
        ...

    @abstractmethod
    def disconnect(self):
        ...


class SmtpServer(MailServer):

    def __init__(self, username, password, host, port, /):
        super().__init__(username, password, host, port)

        # Main strategy to look up main server,
        # Use to handle in the imap server
        #
        self._server: typing.Optional[smtplib.SMTP] = None

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()

    def connect(self):
        try:
            self._server = smtplib.SMTP_SSL(self._host, self._port)
            self._server.login(self._username, self._password)
            _logger.info(
                f"- {__SMTP_NAME__} [{self._user}] Connected SMTP successfully: {self._host}:{self._port}"
            )
            return self
        except smtplib.SMTPAuthenticationError as e:
            # 235 == 'Authentication successful'
            assert e.smtp_code == 235, "Login SMTP Server failed"
        except Exception as ex:
            _logger.critical(
                f'- {__SMTP_NAME__} [{self._user}] Cannot connect with SMTP Server\n'
                f'host: {self._host}\n'
                f'port: {self._port}'
            )
            assert ex == "", "Cannot connect with SMTP Server"
            # raise ex

    def disconnect(self):
        self._server.close()
        _logger.info(f"- {__SMTP_NAME__} [{self._user}] Disconnected SMTP server: {self._host}:{self._port}")

    def send(self, email_info: EmailInfo, *, multipart="plain", message_id=str(uuid.uuid4())):
        timezone = strftime("%z", localtime())  # Timezone local
        date = datetime.now().strftime("%a, %-d %b %Y %H:%M:%S")  # Date time local
        max_content = 65
        email_content = (
            email_info.content if len(email_info.content) <= max_content
            else email_info.content[:max_content] + " ..."
        )

        _logger.info(f"- {__SMTP_NAME__} [{self._user}] Sending an email to {email_info.to!r}:")
        _logger.info(f"  - Subject: {email_info.subject!r}")
        _logger.info(f"  - Content: {email_content!r}")
        _logger.debug(json.dumps(email_info.data, indent=2))
        # Added data to message
        message = MIMEMultipart()
        message["Date"] = f"{date} {timezone}"
        message["From"] = self._username
        message["To"] = email_info.to
        message["Cc"] = email_info.cc
        message["Bcc"] = email_info.bcc
        message["Subject"] = email_info.subject
        message["Message-ID"] = message_id

        if email_info.attachment_files:
            pass
        elif email_info.content:
            part = MIMEText(email_info.content, multipart)
            message.attach(part)
        else:
            text = """
            Hi,
            How are you?

            This message is sent by Automation Team,
            It has problems please contact skype: thinh.nguyenduc

            Thank you. Best regards !!!!
            """
            part = MIMEText(text, "plain")
            message.attach(part)

        msg_text = message.as_string()

        # Send the email
        to_addrs = [_email.strip() for _email in email_info.to.split(',') if '@' in _email]
        try:
            self._server.sendmail(msg=msg_text, from_addr=email_info.sender, to_addrs=to_addrs)
        except smtplib.SMTPResponseException as e:
            # 250 == 'Send mail successful'
            assert e.smtp_code == 250, e.smtp_error

        # time.sleep(2)  # Wait a bit for sending email
        return message["Message-ID"]


class ImapServer(MailServer):
    # https://www.rfc-editor.org/rfc/rfc3501#section-6.4.4
    def __init__(self, username, password, host, port, /, *, mailbox=None):
        super().__init__(username, password, host, port)

        # Use to direct to box in the email
        # Default is: INBOX
        #
        self._mailbox: typing.Optional[ImapFolder] = mailbox or ImapFolder.INBOX

        # Main strategy to look up main server,
        # Use to handle in the imap server
        #
        self._server: typing.Optional[imaplib.IMAP4_SSL] = None

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()

    @property
    def mailbox(self):
        return self._mailbox

    @mailbox.setter
    def mailbox(self, value):
        self._mailbox = value

    def connect(self):
        try:
            self._server = imaplib.IMAP4_SSL(host=self._host, port=self._port, timeout=__TIMEOUT__)
            self._server.login(self._username, self._password)
            _logger.info(f"- {__IMAP_NAME__} [{self._user}] Connected IMAP successfully: {self._host}:{self._port}")
            return self
        except Exception as ex:
            _logger.critical(
                f'- {__IMAP_NAME__} [{self._user}] Cannot connect with IMAP Server\n'
                f'host: {self._host}\n'
                f'port: {self._port}'
            )
            assert ex == "", "Cannot connect with IMAP Server"
            # raise ex

    def disconnect(self):
        # Close the connection
        if not self._server.close:
            self._server.close()

        # Logout from the account
        self._server.logout()
        _logger.info(f"- {__IMAP_NAME__} [{self._user}] Disconnected IMAP server: {self._host}:{self._port}")

    def get_mail_list(self, charset=None, criteria="ALL"):
        # Selected mail boxes
        _logger.info(f"- {__IMAP_NAME__} [{self._user}] Get list from mailbox: {self._mailbox}")
        status = self._server.select(self._mailbox)[0]
        if status == "NO":
            return []

        # Search email by criteria and charset
        # https://www.rfc-editor.org/rfc/rfc3501#section-6.4.4 (Search Command)
        search_status, raw_email_numbers = self._server.search(charset, criteria)

        # Fetch all email by messages from bytes
        # https://www.rfc-editor.org/rfc/rfc3501#section-6.4.5
        mail_list = list()
        email_numbers = raw_email_numbers[0].split()
        for email_number in email_numbers:
            fetch_status, msg_data = self._server.fetch(email_number, "(RFC822)")
            fetch_uid_status, uid_data = self._server.fetch(email_number, "(UID)")

            if fetch_status != "OK":
                _logger.error(
                    f"Fetch is not completed \n"
                    f". Mail Number : {email_number!r}"
                    f". Status      : {fetch_status!r}"
                )
                continue

            msg = email.message_from_bytes(msg_data[0][1])
            mail_uid = int(uid_data[0].decode("utf-8").split(" ")[-1].strip(')'))
            mail_list.append(
                {
                    "raw_email": msg,
                    "email_no": email_number,
                    "email_id": str(msg["x-flo-job-id"]),
                    "message_id": msg["message-id"],
                    "from": msg['from'],
                    "subject": str(msg["subject"]),
                    "object_uid": dict(
                        uid=mail_uid,
                        path=self._mailbox
                    ),
                }
            )
        return mail_list

    def delete_emails_in_mailbox(self):
        search_criteria = "ALL"
        charset = None  # All

        status = self._server.select(self._mailbox)[0]
        if status == "NO":
            return
        resp, raw_msg_numbers = self._server.search(charset, search_criteria)
        _logger.info(f"- {__IMAP_NAME__} [{self._user}] Mailbox: {self._mailbox}")
        _logger.debug(f"- {__IMAP_NAME__} [{self._user}] Search response: {resp}")  # e.g. OK
        # e.g. ['1 2'] A list, with string of message IDs
        _logger.info(f"- {__IMAP_NAME__} [{self._user}] Message numbers: {raw_msg_numbers}")
        msg_numbers = raw_msg_numbers[0].split()

        _logger.info(f"- {__IMAP_NAME__} [{self._user}] Delete emails in {self._mailbox!r} permanently")
        for msg_number in msg_numbers:
            resp_code, msg_data = self._server.fetch(msg_number, "(RFC822)")
            msg = email.message_from_bytes(msg_data[0][1])

            self._server.store(msg_number, "+FLAGS", FlagEmail.DELETED)

            _logger.info(f' ‣ Subject:  {msg["subject"]!r}')

        # permanently remove mails that are marked as deleted
        self._server.expunge()

    def delete_email_by_subjects(self, subjects=None, *, totality=False, mails=None):
        mail_list = mails or self.get_mail_list()
        if totality:
            _logger.info(f"- {__IMAP_NAME__} [{self._user}] Deleted all mail list")
            emails = (_mail["email_no"] for _mail in mail_list)
        elif isinstance(subjects, list) or isinstance(subjects, tuple):
            _logger.info(f"- {__IMAP_NAME__} [{self._user}] Deleted lists email: {subjects}")
            emails = (_mail["email_no"] for _mail in mail_list if _mail["subject"] in subjects)
        else:
            _logger.info(f"- {__IMAP_NAME__} [{self._user}] Deleted email has subject: {subjects}")
            emails = (_mail["email_no"] for _mail in mail_list if subjects in _mail["subject"])

        _logger.info(f"- {__IMAP_NAME__} [{self._user}] Delete email permanently")
        _logger.info(f" ‣ Subject: {subjects!r}")
        for email_no in emails:
            self._server.store(email_no, "+FLAGS", FlagEmail.DELETED)
        self._server.expunge()

    def move_email_to_folder(self, folder_name, /, *, subject=None):
        mail_list = list()
        for mail in self.get_full_email_data(subject):
            _logger.info(
                f"- {__IMAP_NAME__} [{self._user}] Move email {mail['subject']!r} "
                f"from {self._mailbox!r} to {folder_name!r}"
            )
            self._server.uid('COPY', mail['email-uid'], folder_name)
            self._server.uid('STORE', mail['email-uid'], '+FLAGS', FlagEmail.DELETED)
            self._server.expunge()

            self._mailbox = folder_name
            mail_data = [item for item in self.get_mail_list() if item["message_id"] == mail['message_id']]
            if not mail_data:
                _logger.error(
                    f"- {__IMAP_NAME__} [{self._user}] "
                    f"Email {mail['subject']!r} is not moved to {folder_name!r} folder"
                )
                continue

            _logger.info(
                f"- {__IMAP_NAME__} [{self._user}] "
                f"Email {mail['subject']!r} has been moved to {folder_name!r} folder"
            )
            mail_list.append(mail_data[0])

        return mail_list

    def get_full_email_data(self, subject=""):
        mail_list = [mail for mail in self.get_mail_list() if subject in mail['subject']]
        for mail in mail_list:
            message_id = mail['message_id']
            result, data = self._server.uid('search', None, 'HEADER Message-ID "' + message_id + '"')
            if result == 'OK' and data[0]:
                mail['email-uid'] = data[0].split()[-1]
        return mail_list

    def delete_mailbox(self):
        if self._mailbox not in MailBoxes.values():
            self._server.delete(self._mailbox)
        else:
            _logger.info(f"- {__IMAP_NAME__} {self._mailbox!r} is default mailbox")

##########################################################################
##########################################################################
#   DEBUGGING FILE EMAIL UTILS                                           #
##########################################################################
##########################################################################


# if __name__ == '__main__':
#     users = ("auto763e90_test_23@flodev.net", "Floware!@#123Floware")
#     subject = "Debugging Email utils 26 Jan 2024"
#
#     def debugging_smtp():
#         smtp_info = (*users, "mail.flodev.net", "465")
#         email_to = "auto763e90_test_23_share1@flodev.net"
#         email_info = EmailInfo(smtp_info[0], email_to, subject=subject)
#
#         with SmtpServer(*smtp_info) as _smtp:
#             _smtp.send(email_info)
#
#     def debugging_imap(mailbox=ImapFolder.INBOX):
#         imap_info = (*users, "imap.flodev.net", "993")
#         with ImapServer(*imap_info) as _imap:
#             _imap.mailbox = mailbox
#             print(_imap.mailbox)
#             _imap.get_full_email_data(subject)
#
#     debugging_smtp()
#     debugging_imap()
