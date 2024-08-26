from src.consts.steps_definition import PREREQUISITE
from src.models.backend import histories_model
from src.routes.base_request import BaseRequests


class Histories(BaseRequests):
    def __init__(self, headers=None):
        self.model = histories_model
        super().__init__(self.model, headers)

    def create(
            self,
            payload=None,
            *,
            step=PREREQUISITE,
            **kwargs
    ):
        if not payload:
            payload = dict(data=[self.model.required()])

        return self.post(payload, step=step, **kwargs)

    def create_by_objects(
            self,
            *,
            object_data_source=None,
            object_data_destination=None,
            source_account_id=0,
            destination_account_id=0,
            step=PREREQUISITE,
            **kwargs
    ):
        default_object_data = dict(
            object_type=None,
            object_uid=None,
            object_href=None,
        )
        object_data_source = object_data_source or default_object_data
        object_data_destination = object_data_destination or default_object_data
        object_data_source = (
            object_data_source if isinstance(object_data_source, list) else [object_data_source]
        )
        object_data_destination = (
            object_data_destination if isinstance(object_data_destination, list) else [object_data_destination]
        )
        payload_data = []
        linked_added = []
        for obj_sou in object_data_source:
            for obj_des in object_data_destination:
                not_cond_1 = obj_sou["object_uid"] == obj_des["object_uid"]
                not_cond_2 = (obj_sou["object_uid"], obj_des["object_uid"]) in linked_added
                not_cond = not_cond_1 or not_cond_2
                if not_cond:
                    continue
                payload_data.append(
                    self.model.required(
                        source_object_uid=obj_sou["object_uid"],
                        source_object_type=obj_sou["object_type"],
                        source_object_href=obj_sou.get("object_href", None),
                        source_account_id=source_account_id,
                        destination_object_uid=obj_des["object_uid"],
                        destination_object_type=obj_des["object_type"],
                        destination_object_href=obj_des.get("object_href", None),
                        destination_account_id=destination_account_id,
                    )
                )
                linked_added.append((obj_sou["object_uid"], obj_des["object_uid"]))
                linked_added.append((obj_des["object_uid"], obj_sou["object_uid"]))

        chunk_size = 50
        item_list_chunked = (
            payload_data[i: i + chunk_size] for i in range(0, len(payload_data), chunk_size)
        )
        data_list = []
        for item in item_list_chunked:
            payload = dict(data=item)
            resp_data = self.post(payload, step=step, **kwargs)["data"]
            data_list.extend(resp_data)
        return dict(data=data_list)
