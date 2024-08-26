from src.utils import json_util, DotDict


class ProjectInfo:
    """
    This class handles project's config data
    """

    config: DotDict = DotDict()
    data: DotDict = DotDict()

    @classmethod
    def set_project_config(cls, config_dict: DotDict):
        cls.config = config_dict

    @classmethod
    def set_config_data(cls, data_dict: DotDict):
        cls.data = data_dict

    @classmethod
    def get_config_data(cls) -> DotDict:
        return cls.data


class ProjectData:
    pre_data: DotDict = DotDict(
        signed_up_users=[],
        opened_files=[],
    )

    @classmethod
    def get_pre_data(
            cls, data_type: str, data_del=False, get_all=False, username=None, **kwargs
    ):
        username = username or ProjectInfo.data.username
        cls.pre_data[username] = cls.pre_data.get(username, dict())
        cls.pre_data[username][data_type] = cls.pre_data[username].get(data_type, dict())
        resp_list = "data" if not data_del else "data_del"
        all_data = cls.pre_data[username][data_type].get(resp_list, [])
        min_id = kwargs.pop("min_id", None)
        if min_id is not None:
            all_data = sorted(
                [item for item in all_data if item.get("id", min_id) > min_id],
                key=lambda x: x.get("id", 0)
            )
        modified_gte = kwargs.pop("modified_gte", None)
        if modified_gte is not None:
            all_data = sorted(
                [item for item in all_data if item.get("updated_date", modified_gte) >= modified_gte],
                key=lambda x: x.get("updated_date", x.get("created_date", 0))
            )
        sort_by = kwargs.pop("sort_by", "")
        if sort_by is not None:
            sort_param = sort_by[1:] if any([sort_by.startswith(o) for o in ["-", "+"]]) else sort_by
            all_data = sorted(all_data, key=lambda x: x.get(sort_param, 0), reverse=sort_by.startswith("-"))

        if kwargs:
            all_data = [
                item for item in all_data if all(
                    [item.get(key) == value for key, value in kwargs.items() if value is not None]
                )
            ]

        if get_all:
            return all_data

        match data_type:
            case "collections":
                available_data = [
                    item for item in all_data if item.get("name") not in [
                        "General",
                        "Play",
                        "Home",
                        "Work",
                        "Archive",
                    ]
                ]
            case "kanbans":
                available_data = [item for item in all_data if item.get("kanban_type") != 1]
            case _:
                available_data = all_data

        return available_data

    @classmethod
    def create_pre_data(
            cls, data_type: str, new_data: list[dict], data_del=False, unique_key="id", sort_params="id",
            list_param=None, username=None
    ):
        resp_list = "data" if not data_del else "data_del"
        # list_param = unique_key if list_param is None else list_param
        if username:
            username = username or ProjectInfo.data.username
            cls.pre_data[username] = cls.pre_data.get(username, dict())
            cls.pre_data[username][data_type] = cls.pre_data[username].get(data_type, dict())

            if not cls.pre_data[username][data_type].get(resp_list):
                cls.pre_data[username][data_type][resp_list] = new_data
            else:
                # Remove duplicate data before add data to list
                existed_id = [item[unique_key] for item in cls.pre_data[username][data_type][resp_list]]
                cls.pre_data[username][data_type][resp_list].extend(
                    item for item in new_data if item[unique_key] not in existed_id
                )

            cls.pre_data[username][data_type][resp_list] = [
                item for item in cls.pre_data[username][data_type][resp_list] if item and item.get(unique_key)
            ]

            # sort data by sort_params
            cls.pre_data[username][data_type][resp_list] = json_util.sort_data_by_params(
                cls.pre_data[username][data_type][resp_list],
                sort_params,
            )

            # # add list_param in case need other data instead of "id"
            # list_param = list_param if not data_del else list_param + "_del"
            # cls.pre_data[username][data_type][list_param] = [
            #     item[list_param.replace("_del", "")] for item in cls.pre_data[username][data_type][resp_list]
            # ]
        else:
            if not cls.pre_data[data_type].get(resp_list):
                cls.pre_data[data_type][resp_list] = new_data
            else:
                # Remove duplicate data before add data to list
                existed_id = [item[unique_key] for item in cls.pre_data[data_type][resp_list]]
                cls.pre_data[data_type][resp_list].extend(
                    item for item in new_data if item[unique_key] not in existed_id
                )

            cls.pre_data[data_type][resp_list] = [
                item for item in cls.pre_data[data_type][resp_list] if item and item.get(unique_key)
            ]

            # sort data by sort_params
            cls.pre_data[data_type][resp_list] = json_util.sort_data_by_params(
                cls.pre_data[data_type][resp_list],
                sort_params,
            )

            # # add list_param in case need other data instead of "id"
            # list_param = list_param if not data_del else list_param + "_del"
            # cls.pre_data[data_type][list_param] = [
            #     item[list_param.replace("_del", "")] for item in cls.pre_data[data_type][resp_list]
            # ]

    @classmethod
    def update_pre_data(
            cls, data_type: str, new_data: list[dict], unique_key="id", sort_params="id", list_param=None,
            username=None
    ):
        resp_list = "data"
        # list_param = unique_key if list_param is None else list_param

        if username:
            username = username or ProjectInfo.data.username
            cls.pre_data[username] = cls.pre_data.get(username, dict())
            cls.pre_data[username][data_type] = cls.pre_data[username].get(data_type, dict())

            if not cls.pre_data[username][data_type].get(resp_list):
                cls.pre_data[username][data_type][resp_list] = []
                return

            if new_data:
                for item in cls.pre_data[username][data_type][resp_list]:
                    for item_data in new_data:
                        if item[unique_key] == item_data[unique_key]:
                            item |= item_data

            # sort data by sort_params
            cls.pre_data[username][data_type][resp_list] = json_util.sort_data_by_params(
                cls.pre_data[username][data_type][resp_list],
                sort_params,
            )

            # # add list_param in case need other data instead of "id"
            # cls.pre_data[username][data_type][list_param] = [
            #     item[list_param] for item in cls.pre_data[username][data_type][resp_list]
            # ]
        else:
            if not cls.pre_data[data_type].get(resp_list):
                cls.pre_data[data_type][resp_list] = []
                return

            if new_data:
                for item in cls.pre_data[data_type][resp_list]:
                    for item_data in new_data:
                        if item[unique_key] == item_data[unique_key]:
                            item |= item_data

            # sort data by sort_params
            cls.pre_data[data_type][resp_list] = json_util.sort_data_by_params(
                cls.pre_data[data_type][resp_list],
                sort_params,
            )

            # # add list_param in case need other data instead of "id"
            # cls.pre_data[data_type][list_param] = [
            #     item[list_param] for item in cls.pre_data[data_type][resp_list]
            # ]

    @classmethod
    def delete_pre_data(
            cls, data_type: str, new_data: list[dict], unique_key="id", sort_params="id", list_param=None,
            username=None
    ):
        resp_list = "data"
        # list_param = unique_key if list_param is None else list_param
        if username:
            username = username or ProjectInfo.data.username
            cls.pre_data[username] = cls.pre_data.get(username, dict())
            cls.pre_data[username][data_type] = cls.pre_data[username].get(data_type, dict())

            if not cls.pre_data[username][data_type].get(resp_list):
                cls.pre_data[username][data_type][resp_list] = []
            else:
                deleted_item = [item[unique_key] for item in new_data]
                if data_type in ["collections"]:
                    for item in sorted(cls.pre_data[username][data_type][resp_list], key=lambda x: x[unique_key]):
                        pre_deleted_item = [item[unique_key] for item in cls.pre_data[username][data_type].get("data_del", [])]
                        if item.get("parent_id") in deleted_item + pre_deleted_item:
                            deleted_item.append(item[unique_key])

                cls.pre_data[username][data_type][resp_list] = [
                    item for item in cls.pre_data[username][data_type][resp_list] if item and (item[unique_key] not in deleted_item)
                ]

                # # add list_param in case need other data instead of "id"
                # cls.pre_data[username][data_type][list_param] = [
                #     item[list_param] for item in cls.pre_data[username][data_type][resp_list]
                # ]
        else:
            if not cls.pre_data[data_type].get(resp_list):
                cls.pre_data[data_type][resp_list] = []
            else:
                deleted_item = [item[unique_key] for item in new_data]
                if data_type in ["collections"]:
                    for item in sorted(cls.pre_data[data_type][resp_list], key=lambda x: x[unique_key]):
                        pre_deleted_item = [item[unique_key] for item in cls.pre_data[data_type].get("data_del", [])]
                        if item.get("parent_id") in deleted_item + pre_deleted_item:
                            deleted_item.append(item[unique_key])

                cls.pre_data[data_type][resp_list] = [
                    item for item in cls.pre_data[data_type][resp_list] if item and item[unique_key] not in deleted_item
                ]

                # # add list_param in case need other data instead of "id"
                # cls.pre_data[data_type][list_param] = [
                #     item[list_param] for item in cls.pre_data[data_type][resp_list]
                # ]

        cls.create_pre_data(
            data_type, new_data, data_del=True, unique_key=unique_key, sort_params=sort_params, list_param=list_param,
            username=username
        )
