import json
import logging
import time

import allure
import socketio

from src.models.backend.real_time_model import EventType, MsgCodeDetail
from src.routes.base import Services
from src.utils import DotDict

_logger = logging.getLogger("pythonConfig")
__TIMEOUT__ = 5
__SOCKET_NAME__ = "[SOCKET]"
_passed_icon = "✓"
_failed_icon = "✘"
_warning_icon = "⚠"


class RealTimeServer:

    def __init__(self, services: Services, socket_url=None):
        # Main property,
        # use it connect to server
        self.services = services
        self.email = self.services.email
        self.username = self.services.username

        self._socket_url = socket_url or self.services.real_time.get_socket()["data"].get("socket_url", "")
        self.sio = socketio.Client()

        self.recv_data = DotDict(
            {
                EventType.hello: [],
                EventType.event: [],
                EventType.chat: [],
                EventType.chat_event: [],
                EventType.notification: [],
            }
        )
        self.recv_list = []
        self.recv_unread = []
        self.recv_msg_code = []  # return list of event based on message_code
        self.recv_latest = None
        self.recv_new = False

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()

    def __update_data(self, event, data):
        self.recv_data[event] = self.recv_data.get(event, [])
        self.recv_data[event].append(json.loads(data))
        self.recv_list.append(json.loads(data))
        self.recv_unread.append(json.loads(data))
        self.recv_latest = json.loads(data)
        self.recv_new = True

    def __handle_events(self):
        @self.sio.on("connect")
        def connect_handler():
            _logger.info(f"- {__SOCKET_NAME__} [{self.username}] Connected!")

        @self.sio.on("connect_error")
        def connect_error_handler(message=None):
            _logger.critical(
                f"{_failed_icon} {__SOCKET_NAME__} [{self.username}] Connection Failed!",
                message,
            )

        @self.sio.on("disconnect")
        def disconnect_handler():
            _logger.info(f"- {__SOCKET_NAME__} [{self.username}] Disconnected!")

        @self.sio.on("*")
        def event_handler(event, data):
            received_time = round(time.time(), ndigits=3)
            resp_json = json.loads(data)
            msg_code = resp_json.get("payload", {}).get("message_code", "")

            _logger.info(
                f'{_passed_icon} {__SOCKET_NAME__} [{self.username}] Received "{event}"! '
                f"[{msg_code}] [{received_time}]"
            )

            response_payload = json.dumps(resp_json, indent=2)
            # allure.attach(
            #     name=f"Request Socket [{event}] [{self.username}]",
            #     body=self._socket_url,
            # )
            allure.attach(
                name=f"Response Socket [{event}] [{self.username}] [{msg_code}] [{received_time}]",
                body=response_payload,
            )

            allure.attach("", f'{"_" * 50}', allure.attachment_type.TEXT)

            _logger.debug("-" * 20)
            _logger.debug("Request info:")
            _logger.debug(f"- User: {self.username}")
            # _logger.debug(f"- Socket URL: {self._socket_url}")
            _logger.debug("Response info:")
            _logger.debug(f"- Socket Event: {event}")
            _logger.debug(f"- Received time: {received_time}")
            _logger.debug(f"- Response Payload:\n{response_payload}")

            self.__update_data(event, data)

    def connect(self):
        self.__handle_events()  # Handle events
        retries = 5
        polling = 5

        for retry in range(1, retries + 1):
            try:
                self.sio.connect(self._socket_url, transports=["websocket"])
                return
            except socketio.exceptions.ConnectionError as err:
                if str(err) == "Already connected":
                    return
                if retry >= retries - 1:
                    _logger.critical(
                        f"{__SOCKET_NAME__} Cannot connect with Socket \n"
                        f"- [Socket URL] {self._socket_url} \n"
                        f"- [Message] {str(err)}"
                    )
                    self.services.report_error_realtime.post(
                        dict(data=self.services.report_error_realtime.model.full_params(
                            error_code=400,
                            error_message=f"Auto Test Report Error - {err}",
                            retries=retry
                        ))
                    )
                    assert str(err) == "", "Cannot connect with Socket"
                else:
                    time.sleep(polling)

    def __handle_message_code(self, message_code=None, content=None, is_any=False):
        if not message_code:
            return dict(
                recv_event=[],
                missing=[]
            )

        recv_event = [
            item
            for code in message_code + content
            for item in self.recv_unread
            if code in str(item)
        ]
        self.recv_msg_code = recv_event or []

        missing_code = [code for code in message_code if code not in str(recv_event)]
        missing_code = [] if is_any and recv_event else missing_code
        missing_content = [cont for cont in content if cont not in str(recv_event)]

        return dict(
            recv_event=recv_event,
            missing=missing_code + missing_content
        )

    def recv(self, timeout=5, amount=0, message_code=None, content=None, is_any=False):
        recv_start = time.time()
        recv_duration = 0
        current_try = 1

        message_code = message_code or []
        message_code = message_code if isinstance(message_code, list) else [message_code]
        message_code = [(item.message_code if isinstance(item, MsgCodeDetail) else item) for item in message_code]

        content = content or []
        content = content if isinstance(content, list) else [content]

        wait_cond = cond_1 = cond_3 = False
        missing_code = None

        while not wait_cond:
            time.sleep(0.1)
            recv_duration += 0.1
            cond_1 = (timeout <= time.time() - recv_start)
            cond_2 = len(self.recv_unread) >= amount if amount else False
            recv_msg_event = self.__handle_message_code(
                message_code=message_code, content=content, is_any=is_any
            )
            recv_event = recv_msg_event["recv_event"]
            missing_code = recv_msg_event["missing"]
            cond_3 = len(recv_event) >= amount and missing_code == []

            wait_cond = any([cond_1, cond_2, cond_3])

            if recv_duration >= 4.9:
                _logger.info(
                    f"- {__SOCKET_NAME__} [{self.username}] "
                    f"Waited for events {', '.join(missing_code or message_code)!r} in 5s ..... ({current_try})"
                )
                recv_duration = 0
                current_try += 1

        if message_code and not cond_3:
            _logger.warning(
                f"{_warning_icon} {__SOCKET_NAME__} [{self.username}] "
                f"Missing events {', '.join(missing_code or message_code)!r} after {timeout}s!"
            )

        if not self.recv_new and not cond_1:
            _logger.warning(
                f"{_warning_icon} {__SOCKET_NAME__} [{self.username}] "
                f"No new event after {timeout}s!"
            )

        message = self.get_unread()
        return message

    def emit(self, event, data):
        self.sio.emit(event, data)

    def get_unread(self):
        message = self.recv_unread
        self.recv_unread = []
        self.recv_new = False
        return message

    def clean_recv_data(self):
        for event in self.recv_data.keys():
            self.recv_data[event] = []

    def clean_recv_list(self):
        self.recv_list = []

    def clean_recv(self):
        self.clean_recv_data()
        self.clean_recv_list()

    def disconnect(self):
        self.sio.disconnect()

#####################################
#####################################
#   DEBUGGING FILE REALTIME UTILS   #
#####################################
#####################################

# if __name__ == '__main__':
#     def debugging_socket():
#         socket_url = ""
#
#         with RealtimeServer(socket_url) as _socket:
#             data = _socket.recv()
#             data_dict = json_util.format_string_to_dict(data)
#             _logger.info(data_dict)
#             time.sleep(1)
#
#
#     debugging_socket()
