import logging
import re
import uuid
from datetime import datetime, timedelta

import vobject
from mimesis import Person
from tqdm import trange

from src.consts.project import PYTHON_CONFIG_LOG
from src.consts.steps_definition import PREREQUISITE, CLEAN
from src.obj.object_enum import ObjectsModel
from src.utils import DotDict, response_util, string_util
from src.utils.response_util import XRequests

logger = logging.getLogger(PYTHON_CONFIG_LOG)

pro_id_caldav = "-//Auto Team/Auto Tests CalDAV//EN-US"
pro_id_carddav = "-//Auto Team/Auto Tests CardDAV//EN-US"

dir_caldav = "/calendarserver.php/calendars/"
dir_carddav = "/addressbookserver.php/addressbooks/"


def _response_dav_common_data(response, **kwargs):
    return DotDict(
        data={},
        response=response,
        content=response.content,
        text=response.text,
        curl=response_util.convert_requests_to_curl(response, **kwargs),
        **vars(response),
    )


def _convert_obj_text_to_dict(
    object_text: str,
    object_type: str = None,
    split_str: str = None,
    start_str: str = None,
    end_str: str = None,
) -> dict:
    if "error" in object_text:
        return dict()
    _object_text = string_util.get_string_between(
        object_text, start_str or "BEGIN:VCALENDAR", end_str or "END:VCALENDAR"
    )
    exclude_keys = ["BEGIN", "END", "PRODID", "VERSION", "CALSCALE", ""]
    split_str = split_str or "\n"
    obj_data = {}
    sub_obj = ""

    if "PHOTO;TYPE" in object_text:
        regex = r"PHOTO;TYPE=image/[^<]+;VALUE=URI:[^<]+END:VCARD"
        photo = re.findall(regex, object_text)

        photo_key, photo_value = (
            photo[0]
            .replace("&amp;", "&")
            .replace("&#13;\n ", "")
            .replace("&#13;\nEND:VCARD", "")
            .split(":", 1)
        )
        obj_data["PHOTO_TYPE"] = photo_key.split(";")[1].split("=")[1]
        obj_data["PHOTO_LINK"] = photo_value
        photo_replace = photo[0].replace("END:VCARD", "")
        _object_text = _object_text.replace(photo_replace, "")

    _object_text_split = _object_text.split(split_str)
    for idx, item in enumerate(_object_text_split):
        item_split = item.split(":", 1)
        if item and (len(item_split) == 1 or item_split[0].startswith(" ")):
            key, value = _object_text_split[idx - 1].split(":", 1)[0], item
            obj_data[key] = obj_data.get(key, "").strip() + item.strip()
            continue
        key, value = item_split if item else ("", "")
        if key == "BEGIN" and value not in ObjectsModel.dav().list_val:
            sub_obj = value
            obj_data[sub_obj] = dict()
        elif key == "END" and value not in ObjectsModel.dav().list_val:
            sub_obj = ""
        elif key not in exclude_keys:
            if sub_obj:
                obj_data[sub_obj][key] = value
            else:
                obj_data[key] = value

    return {
        "object_type": (
            object_type
            or next((d for d in ObjectsModel.dav().list_val if d in object_text), None)
        ),
        "object_uid": obj_data.get("UID"),
        **obj_data,
        "sabre_object": object_text,
    }


# ------ #
# CREATE #
# ------ #


def payload_calendar(title=None, color=None, description=None):
    current_date = datetime.now()
    title = title or "Untitled Collection"
    return f"""<c:mkcalendar xmlns:d="DAV:" xmlns:cs="http://calendarserver.org/ns/"
    xmlns:c="urn:ietf:params:xml:ns:caldav" xmlns:a="http://apple.com/ns/ical/">
        <d:set>
            <d:prop>
                <d:displayname>{title}</d:displayname>
                <c:calendar-description xml:lang="en">{description or title}</c:calendar-description>
                <a:calendar-color>{color or '#F83A22'}</a:calendar-color>
                <c:supported-calendar-component-set>
                    <c:comp name="VEVENT"/>
                    <c:comp name="VTODO"/>
                    <c:comp name="VJOURNAL"/>
                    <c:comp name="VFREEBUSY"/>
                    <c:comp name="VALARM"/>
                </c:supported-calendar-component-set>
                <c:calendar-timezone xmlns:c="urn:ietf:params:xml:ns:caldav">
                    BEGIN:VCALENDAR
                    VERSION:2.0
                    PRODID:{pro_id_caldav}
                    CALSCALE:GREGORIAN
                    BEGIN:VTIMEZONE
                    TZID:Asia/Ho_Chi_Minh
                    BEGIN:DAYLIGHT
                    DTSTART:{current_date.strftime("%Y%m%dT%H%M%SZ")}
                    TZOFFSETFROM:-0700
                    TZOFFSETTO:-0700
                    RRULE:FREQ=YEARLY;BYDAY=2SU;BYMONTH=3
                    TZNAME:CDT
                    END:DAYLIGHT
                    BEGIN:STANDARD
                    DTSTART:{current_date.strftime("%Y%m%dT%H%M%SZ")}
                    TZOFFSETFROM:-0700
                    TZOFFSETTO:-0700
                    RRULE:FREQ=YEARLY;BYDAY=1SU;BYMONTH=11
                    TZNAME:CST
                    END:STANDARD
                    END:VTIMEZONE
                    END:VCALENDAR
                </c:calendar-timezone>
            </d:prop>
        </d:set>
    </c:mkcalendar>"""


def create_calendar(**kwargs):
    # Create calendar using method MKCALENDAR
    calendar_uri = kwargs.get("calendar_uri", str(uuid.uuid4()))
    payload_raw = kwargs.get("payload", None) or payload_calendar(
        kwargs.get("title") or "Title " + calendar_uri,
        kwargs.get("color") or "#F83A22",
    )
    payload = payload_raw.encode("utf-8")
    object_href = ObjectsModel.object_href_string(
        ObjectsModel.COLLECTION, email=kwargs["username"], calendar_uri=calendar_uri
    )
    full_url = f"{kwargs['url_sabredav']}{object_href}"
    resp = XRequests.request(
        "MKCALENDAR", url=full_url, auth=kwargs["auth"], data=payload,
        step=kwargs.get("step", PREREQUISITE),
        check_code=kwargs.get("check_code", [201, 405])
    )

    # 201: Created successfully
    # 405: Already exists
    _status_code = resp.status_code
    assert _status_code in [
        201,
        405,
    ], f"Failed create SabreDAV Calendar!\nStatus Code: {_status_code!r}"

    resp = _response_dav_common_data(resp)
    resp["data"] = dict(
        calendar_uri=calendar_uri,
        object_href=object_href,
        payload=payload_raw,
    )

    return resp


def payload_note(object_uid, **kwargs):
    current_date = datetime.now()
    cal = vobject.iCalendar()
    cal.add("PRODID").value = pro_id_caldav
    cal.add("CALSCALE").value = "GREGORIAN"
    vjournal = cal.add(
        "VJOURNAL"
    )  # This will add type of object into VCALENDAR (VJOURNAL = NOTE Object)
    vjournal.add("UID").value = object_uid
    vjournal.add("SUMMARY").value = kwargs.get(
        "title", "title " + str(uuid.uuid1()).split("-")[0]
    )
    vjournal.add("DESCRIPTION").value = kwargs.get(
        "description", "sentence " + str(uuid.uuid1()).replace("-", " ")
    )
    vjournal.add("CREATED").value = current_date
    vjournal.add("DTSTAMP").value = current_date
    vjournal.add("LAST-MODIFIED").value = current_date
    vjournal.add("SEQUENCE").value = "1"
    vjournal.add("X-LCL-STAR").value = "TRUE" if kwargs.get("star") else "FALSE"
    vjournal.add("X-FLOWARE-DETAIL-STATE").value = "1"
    vjournal.add("X-LCL-NOTECONTENT").value = "PHA+UXVhbmcgQnVpPC9wPg=="
    vjournal.add("X-LCL-INLINEATTACHMENTS").value = "W10="

    sabre_object_raw = cal.serialize()
    return sabre_object_raw


def payload_todo(object_uid, **kwargs):
    current_date = datetime.now()
    cal = vobject.iCalendar()
    cal.add("PRODID").value = pro_id_caldav
    cal.add("CALSCALE").value = "GREGORIAN"
    vtodo = cal.add(
        "VTODO"
    )  # This will add type of object into VCALENDAR (VTODO = TOD0 Object)
    vtodo.add("UID").value = object_uid
    vtodo.add("SUMMARY").value = kwargs.get(
        "title", "title " + str(uuid.uuid1()).split("-")[0]
    )
    vtodo.add("DESCRIPTION").value = kwargs.get(
        "description", "sentence " + str(uuid.uuid1()).replace("-", " ")
    )
    vtodo.add("CREATED").value = current_date
    vtodo.add("DTSTAMP").value = current_date
    vtodo.add("LAST-MODIFIED").value = current_date
    vtodo.add("DURATION").value = timedelta(minutes=30)
    vtodo.add("X-LCL-STAR").value = "TRUE" if kwargs.get("star") else "FALSE"
    vtodo.add("X-FLOWARE-DETAIL-STATE").value = "16"

    sabre_object_raw = cal.serialize()
    return sabre_object_raw


def payload_event(object_uid, **kwargs):
    current_date = datetime.now()
    start_time = kwargs.get("start_time") or current_date + timedelta(minutes=5)
    cal = vobject.iCalendar()
    cal.add("PRODID").value = pro_id_caldav
    cal.add("CALSCALE").value = "GREGORIAN"
    vevent = cal.add(
        "VEVENT"
    )  # This will add type of object into VCALENDAR (VEVENT = EVENT Object)
    vevent.add("UID").value = object_uid
    vevent.add("SUMMARY").value = kwargs.get(
        "title", "title " + str(uuid.uuid1()).split("-")[0]
    )
    vevent.add("DESCRIPTION").value = kwargs.get(
        "description", "sentence " + str(uuid.uuid1()).replace("-", " ")
    )
    vevent.add("CREATED").value = current_date
    vevent.add("DTSTAMP").value = current_date
    vevent.add("LAST-MODIFIED").value = current_date
    vevent.add("DTSTART").value = start_time
    vevent.add("DTEND").value = kwargs.get("end_time") or (
        start_time + timedelta(minutes=30)
    )
    vevent.add("X-FLOWARE-DETAIL-STATE").value = "32"
    """
    # some custom fields off the Event/Schedule
    Note: This value will be generate by the client app, it will be used when the user start the call

    # Required fields
    X-FLOWARE-CHANNEL-ID: To know which channel the event belongs to
    X-FLOWARE-CHANNEL-UID: Use to create link between Channel and schedule of the Call
    X-FLOWARE-MEETING-ID: To know which meeting this event can connect to.  (It is external meeting id).

    # Optional fields
    X-FLOWARE-CONFERENCE: Support joining meetings from Flo Web.
    """
    if kwargs.get("channel_id"):
        vevent.add("X-FLOWARE-INVITEE-UID").value = object_uid
        vevent.add("X-FLOWARE-MEETING-ID").value = kwargs.get(
            "external_meeting_id", None
        ) or str(uuid.uuid4())
        vevent.add("X-FLOWARE-CHANNEL-ID").value = str(kwargs["channel_id"])
        vevent.add("X-FLOWARE-CHANNEL-UID").value = kwargs["channel_uid"]

    if kwargs.get("conference"):
        vevent.add("X-FLOWARE-CONFERENCE").value = kwargs["conference"]

    # This will add type of object into VEVENT (VALARM = ALARM Object)
    valarm = vevent.add("VALARM")
    # Set the alarm properties
    valarm.add("trigger").value = timedelta(seconds=0)
    valarm.trigger.value_param = "DURATION"
    valarm.add("ACTION").value = "DISPLAY"
    valarm.add("SUMMARY").value = "Reminder"
    valarm.add("DESCRIPTION").value = "Reminder"

    sabre_object_raw = cal.serialize()
    return sabre_object_raw


def payload_contact(object_uid, **kwargs):
    current_date = datetime.now().strftime("%Y-%m-%dT%XZ")
    fullname = kwargs.get("fullname", Person().full_name())
    split_name = fullname.split(" ")
    firstname = split_name[0]
    lastname = split_name[-1] if " " in fullname else ""
    email = kwargs.get("email", Person().email())

    card = vobject.vCard()
    card.add("UID").value = object_uid
    card.add("N").value = vobject.vcard.Name(
        family=lastname,
        given=firstname,
        additional=split_name[1] if len(split_name) > 2 else "",
    )
    card.add("FN").value = fullname
    card.add("REV").value = current_date
    card.add("X-LCL-VIP").value = "TRUE" if kwargs.get("vip") else "FALSE"
    card.add("X-FLOWARE-DETAIL-STATE").value = "512"
    card.add("EMAIL").value = email
    card.email.type_param = "INTERNET"
    card.add("PRODID").value = pro_id_carddav

    sabre_object_raw = card.serialize()

    if kwargs.get("photo"):
        photo = (
            f"PHOTO;ENCODING=b;"
            f'TYPE={kwargs.get("photo_type", "JPEG").upper()}:{kwargs.get("photo")}\r\nEND:VCARD'
        )
        sabre_object_raw = sabre_object_raw.replace("END:VCARD", photo)

    return sabre_object_raw


def create_an_object(object_type, **kwargs):
    # Create sabreDav object using method PUT
    object_uid = kwargs.pop("object_uid", None) or str(uuid.uuid4())

    sabre_object_raw = kwargs.get("sabre_object", None)
    if not sabre_object_raw:
        match object_type:
            case _ if object_type in [ObjectsModel.OBJ_KEY_NOTE, ObjectsModel.NOTE]:
                sabre_object_raw = payload_note(object_uid, **kwargs)
            case _ if object_type in [ObjectsModel.OBJ_KEY_TODO, ObjectsModel.TODO]:
                sabre_object_raw = payload_todo(object_uid, **kwargs)
            case _ if object_type in [
                ObjectsModel.OBJ_KEY_EVENT,
                ObjectsModel.EVENT,
                ObjectsModel.SCHEDULE_CALL,
            ]:
                sabre_object_raw = payload_event(object_uid, **kwargs)
            case _ if object_type in [
                ObjectsModel.OBJ_KEY_CONTACT,
                ObjectsModel.CONTACT,
            ]:
                sabre_object_raw = payload_contact(object_uid, **kwargs)
    sabre_object = sabre_object_raw.encode("utf-8")

    object_href = (
        ObjectsModel.object_href_string(
            object_type,
            email=kwargs["username"],
            calendar_uri=kwargs.get("calendar_uri", None),
            object_uid=object_uid,
        )
        if not kwargs.get("object_href")
        else kwargs["object_href"]
    )
    full_url = f"{kwargs['url_sabredav']}{object_href}"

    resp = XRequests.put(
        url=full_url, auth=kwargs["auth"], data=sabre_object,
        step=kwargs.get("step", PREREQUISITE),
        check_code=kwargs.get("check_code", [201, 204])
    )

    _status_code = resp.status_code
    assert _status_code in [201, 204], (
        f"Failed create SabreDAV {ObjectsModel.convert_to_object_key(object_type)}!\n"
        f"Status Code: {_status_code!r}"
    )

    resp = _response_dav_common_data(resp)
    resp["data"] = dict(
        calendar_uri=kwargs.get("calendar_uri", object_href.rstrip("/").split("/")[-2]),
        object_href=object_href,
        **_convert_obj_text_to_dict(
            sabre_object_raw,
            split_str="\r\n",
        ),
    )
    return resp


def create_note(**kwargs):
    # Create calendar object (Note) using method PUT
    return create_an_object(ObjectsModel.NOTE, **kwargs)


def create_todo(**kwargs):
    # Create calendar object (T0D0) using method PUT
    return create_an_object(ObjectsModel.TODO, **kwargs)


def create_event(**kwargs):
    # Create calendar object (Event) using method PUT
    return create_an_object(ObjectsModel.EVENT, **kwargs)


def create_contact(**kwargs):
    # Create card (Contact) using method PUT
    return create_an_object(ObjectsModel.CONTACT, **kwargs)


def create_multiple_objects(object_type, amount, /, **kwargs):
    if kwargs.get("real_objects", True) is False:
        logger.info(f"   - Fake {amount} {ObjectsModel.convert_to_object_key(object_type)!r} objects")
        calendar_uri = kwargs.get("calendar_uri", None)
        return dict(
            data=[
                ObjectsModel.random_objects_data(
                    object_uid=None, object_type=object_type, calendar_uri=calendar_uri
                )
                | dict(calendar_uri=calendar_uri)
                for _ in range(amount)
            ]
        )
    object_uid = kwargs.pop("object_uid", None)
    object_uid = object_uid if isinstance(object_uid, list) else [object_uid]
    object_uid = object_uid + [None for _ in range(amount - len(object_uid))]
    multiple_data = dict(data=[])
    for i in trange(amount):
        multiple_data["data"].append(
            create_an_object(object_type, object_uid=object_uid[i], **kwargs)["data"]
        )

    return multiple_data


def create_multiple_notes(amount=1, **kwargs):
    return create_multiple_objects(ObjectsModel.NOTE, amount, **kwargs)


def create_multiple_todos(amount=1, **kwargs):
    return create_multiple_objects(ObjectsModel.TODO, amount, **kwargs)


def create_multiple_events(amount=1, **kwargs):
    return create_multiple_objects(ObjectsModel.EVENT, amount, **kwargs)


def create_multiple_contacts(amount=1, **kwargs):
    return create_multiple_objects(ObjectsModel.CONTACT, amount, **kwargs)


# --- #
# GET #
# --- #


def propfind_calendar(**kwargs):
    # Get calendar detail using method PROPFIND
    object_uid = (
        f"{kwargs.get('object_uid', '')}.ics" if kwargs.get("object_uid", "") else ""
    )
    object_href = (
        f"{dir_caldav}{kwargs['username']}/{kwargs.get('calendar_uri', '')}/{object_uid}"
        if not kwargs.get("object_href")
        else kwargs["object_href"]
    )
    full_url = f"{kwargs['url_sabredav']}{object_href}"
    prop = (
        "<c:calendar-data />" if object_uid else kwargs.get("prop", "<d:displayname />")
    )

    resp = XRequests.request(
        method="PROPFIND",
        url=full_url,
        auth=kwargs["auth"],
        headers=dict(Depth=str(kwargs.get("headers_depth", "1"))),
        data=f"""
        <propfind xmlns="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"
        xmlns:cs="http://calendarserver.org/ns/" xmlns:d="DAV:" xmlns:a="http://apple.com/ns/ical/">
            <d:prop>
                {prop}
            </d:prop>
        </propfind>
        """,
        step=kwargs.get("step", PREREQUISITE),
        check_code=kwargs.get("check_code", 207)
    )
    resp = _response_dav_common_data(resp)
    resp["data"] = (
        dict(
            calendar_uri=kwargs.get(
                "calendar_uri", object_href.rstrip("/").split("/")[-2]
            ),
            object_href=object_href,
        )
        | _convert_obj_text_to_dict(resp.text)
        if ".ics" in object_href
        else dict()
    )

    return resp


def propfind_contact(**kwargs):
    # Get calendar detail using method PROPFIND
    object_uid = (
        f"{kwargs.get('object_uid', '')}.vcf" if kwargs.get("object_uid", "") else ""
    )
    object_href = (
        f"{dir_carddav}{kwargs['username']}/{kwargs['username']}/{object_uid}"
        if not kwargs.get("object_href")
        else kwargs["object_href"]
    )
    full_url = f"{kwargs['url_sabredav']}{object_href}"

    resp = XRequests.request(
        method="PROPFIND",
        url=full_url,
        auth=kwargs["auth"],
        data="""
        <propfind xmlns="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav"
        xmlns:cs="http://calendarserver.org/ns/" xmlns:d="DAV:">
            <d:prop>
                <card:address-data />
            </d:prop>
        </propfind>
        """,
        step=kwargs.get("step", PREREQUISITE),
        check_code=kwargs.get("check_code", 207)
    )
    resp = _response_dav_common_data(resp)
    resp["data"] = dict(
        object_href=object_href,
        **_convert_obj_text_to_dict(
            resp.text,
            object_type=ObjectsModel.CONTACT,
            split_str="&#13;\n",
            start_str="BEGIN:VCARD",
            end_str="END:VCARD",
        ),
    )

    return resp


def report_all_calendar_objects(calendar_uri, **kwargs):
    # Get calendar objects using method REPORT
    object_href = (
        f"{dir_caldav}{kwargs['username']}/{calendar_uri}/"
        if not kwargs.get("object_href")
        else kwargs["object_href"]
    )
    full_url = f"{kwargs['url_sabredav']}{object_href}"

    resp = XRequests.request(
        method="REPORT",
        url=full_url,
        auth=kwargs["auth"],
        headers=dict(Depth=str(kwargs.get("headers_depth", "1"))),
        data="""
        <d:sync-collection xmlns:d="DAV:" xmlns:cs="http://calendarserver.org/ns/"
        xmlns:c="urn:ietf:params:xml:ns:caldav">
            <d:sync-token />
            <d:sync-level />
            <d:prop>
                <c:calendar-data />
            </d:prop>
        </d:sync-collection>
        """,
        step=kwargs.get("step", PREREQUISITE),
        check_code=kwargs.get("check_code", 207)
    )

    return resp


def report_all_contact_objects(**kwargs):
    # Get contact objects using method REPORT
    object_href = (
        f"{dir_carddav}{kwargs['username']}/{kwargs['username']}/"
        if not kwargs.get("object_href")
        else kwargs["object_href"]
    )
    full_url = f"{kwargs['url_sabredav']}{object_href}"

    resp = XRequests.request(
        method="REPORT",
        url=full_url,
        auth=kwargs["auth"],
        headers=dict(Depth="1"),
        data="""
        <card:addressbook-query xmlns:d="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav">
            <d:prop>
                <card:address-data />
            </d:prop>
        </card:addressbook-query>
        """,
        step=kwargs.get("step", PREREQUISITE),
        check_code=kwargs.get("check_code", 207)
    )

    return resp


# ------ #
# DELETE #
# ------ #


def delete_calendar(**kwargs):
    # Delete calendar using method DELETE
    object_href = f"{dir_caldav}{kwargs['username']}/{kwargs['calendar_uri']}"
    full_url = f"{kwargs['url_sabredav']}{object_href}"

    resp = XRequests.delete(
        url=full_url, auth=kwargs["auth"],
        step=kwargs.get("step", CLEAN),
        check_code=kwargs.get("check_code", [204, 404])
    )

    _status_code = resp.status_code
    assert _status_code in [
        204,
        404,
    ], f"Failed Delete SabreDAV Calendar!\nStatus Code: {_status_code!r}"

    return resp


def delete_an_object(object_type=None, **kwargs):
    # Delete sabreDav object using method DELETE
    object_uid = kwargs.get("object_uid", None)
    object_href = (
        ObjectsModel.object_href_string(
            object_type,
            email=kwargs["username"],
            calendar_uri=kwargs.get("calendar_uri", None),
            object_uid=object_uid,
        )
        if not kwargs.get("object_href")
        else kwargs["object_href"]
    )
    full_url = f"{kwargs['url_sabredav']}{object_href}"

    resp = XRequests.delete(
        url=full_url, auth=kwargs["auth"],
        step=kwargs.get("step", CLEAN),
        check_code=kwargs.get("check_code", [204, 404])
    )

    _status_code = resp.status_code
    assert _status_code in [204, 404], (
        f"Failed Delete SabreDAV {ObjectsModel.convert_to_object_key(object_type) or 'CalDav'}!\n"
        f"Status Code: {_status_code!r}"
    )

    return resp


def delete_multiple_objects(objects_data, calendar_uri=None, **kwargs):
    for i in trange(len(objects_data)):
        object_type = objects_data[i]["object_type"]
        match object_type:
            case _ if object_type in [
                ObjectsModel.OBJ_KEY_CONTACT,
                ObjectsModel.CONTACT,
            ]:
                kwargs |= dict(object_uid=objects_data[i]["object_uid"])
            case _:
                kwargs |= (
                    dict(object_href=objects_data[i]["object_href"])
                    if not calendar_uri
                    else dict(object_uid=objects_data[i]["object_uid"])
                )
        delete_an_object(object_type, calendar_uri=calendar_uri, **kwargs)


def delete_calendar_object(**kwargs):
    # Delete calendar object using method DELETE
    object_uid = (
        f"{kwargs.get('object_uid', '')}.ics" if kwargs.get("object_uid", "") else ""
    )
    object_href = (
        f"{dir_caldav}{kwargs['username']}/{kwargs.get('calendar_uri', '')}/{object_uid}"
        if not kwargs.get("object_href")
        else kwargs["object_href"]
    )
    kwargs.pop("object_href", None)
    return delete_an_object(object_href=object_href, **kwargs)


def delete_contact(**kwargs):
    # Delete card using method DELETE
    return delete_an_object(ObjectsModel.CONTACT, **kwargs)


# ----- #
# SHARE #
# ----- #


def payload_sharee(
    email="None",
    access="read-write",
    name="Auto Team",
    comment="Share Calendar",
    **kwargs,
):
    """
    param access: ["shared-owner", "read-write", "read", "no-access"]
    return: string
    """
    return f"""<D:sharee>
            <D:href>mailto:{email}</D:href>
            <D:prop>
                <D:displayname>{name}</D:displayname>
            </D:prop>
            <D:comment>{comment}</D:comment>
            <D:share-access>
                <D:{access} />
            </D:share-access>
        </D:sharee>
    """


def post_share_calendar(**kwargs):
    # Share calendar using method POST (This API is custom by web team)
    object_href = f"/calendars/{kwargs['username']}/{kwargs['calendar_uri']}"
    full_url = f"{kwargs['url_sabredav']}{object_href}"

    payload_raw = f"""<?xml version="1.0" encoding="utf-8" ?>
        <D:share-resource xmlns:D="DAV:">
            {kwargs.get("payload_sharee", payload_sharee())}
        </D:share-resource>"""

    payload = payload_raw.encode("utf-8")

    resp = XRequests.request(
        method="POST",
        url=full_url,
        auth=kwargs["auth"],
        headers={"Content-Type": 'application/davsharing+xml; charset="utf-8"'},
        data=payload,
        step=kwargs.get("step", PREREQUISITE),
        check_code=kwargs.get("check_code", 200)
    )

    _status_code = resp.status_code
    assert (
        _status_code == 200
    ), f"Failed Share SabreDAV Calendar!\nStatus Code: {_status_code!r}"

    resp = _response_dav_common_data(resp)
    resp["data"] = dict(payload=payload_raw)

    return resp


def propfind_share_calendar(**kwargs):
    # Get shared calendar detail using method PROPFIND (This API is custom by web team)
    object_href = f"/calendars/{kwargs['username']}/{kwargs['calendar_uri']}"
    full_url = f"{kwargs['url_sabredav']}{object_href}"

    resp = XRequests.request(
        method="PROPFIND",
        url=full_url,
        auth=kwargs["auth"],
        headers=dict(Depth=str(kwargs.get("headers_depth", "0"))),
        data="""<?xml version="1.0" encoding="UTF-8"?>
            <A:propfind xmlns:A="DAV:">
              <A:prop>
                <A:current-user-principal/>
                <A:displayname/>
                <A:invite/>
                <A:share-access/>
              </A:prop>
            </A:propfind>
        """,
        step=kwargs.get("step", PREREQUISITE),
        check_code=kwargs.get("check_code", 207)
    )

    return resp


def delete_leave_share_calendar(**kwargs):
    # Leave shared calendar using method DELETE (This API is custom by web team)
    object_href = f"/calendars/{kwargs['username']}/{kwargs['calendar_uri']}"
    full_url = f"{kwargs['url_sabredav']}{object_href}"

    resp = XRequests.delete(
        url=full_url, auth=kwargs["auth"],
        step=kwargs.get("step", PREREQUISITE),
        check_code=kwargs.get("check_code", [204, 404])
    )

    _status_code = resp.status_code
    assert _status_code in [
        204,
        404,
    ], f"Failed Leave share SabreDAV Calendar!\nStatus Code: {_status_code!r}"

    return resp
