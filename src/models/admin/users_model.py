from src.obj.project_data import ProjectInfo
from src.utils import DotDict


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url_admin.users,
        url_me=ProjectInfo.data.url_admin.users_me,
        url_recover_deleted=ProjectInfo.data.url_admin.users_recover_deleted,
        url_freeze=ProjectInfo.data.url_admin.users_freeze,
        url_unfreeze=ProjectInfo.data.url_admin.users_unfreeze,
        url_export=ProjectInfo.data.url_admin.users_export,
        url_terminate=ProjectInfo.data.url_admin.users_terminate,
        url_frozen=ProjectInfo.data.url_admin.users_frozen,
        url_frozen_export=ProjectInfo.data.url_admin.users_frozen_export,
        url_2fa_status=ProjectInfo.data.url_admin.users_2fa_status,
        url_2fa_enable=ProjectInfo.data.url_admin.users_2fa_enable,
        url_2fa_login=ProjectInfo.data.url_admin.users_2fa_login,
        url_2fa_verification=ProjectInfo.data.url_admin.users_2fa_verification
    ))
