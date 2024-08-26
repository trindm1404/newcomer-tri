import re

from src.utils import response_util


def cook_labels(test_labels: list[dict], test_name, single_test):
    cooked_labels = []
    if any([item == test_name for item in single_test]):
        return cooked_labels

    for item in test_labels:
        if item["name"] in ("parentSuite", "suite", "tag"):
            cooked_labels.append(item)

    return cooked_labels


def remove_passed_attach_log(json_obj, passed_attach_files, failed_attach_files):
    if json_obj["status"] == "passed" or any(
        item in json_obj["name"].lower() for item in ["benchmark", "migrate"]
    ):
        passed_attach_files.extend(
            attach_file["source"] for attach_file in json_obj.get("attachments", "")
        )
        json_obj.pop("attachments", None)
    # Collect attach log file name if status is not passed
    else:
        failed_attach_files.extend(
            attach_file["source"] for attach_file in json_obj.get("attachments", "")
        )


def get_highest_response_time(description_html):
    msg_response_time = ["Check response time", "Verify response time"]
    # r'[\d\.\d]+' regex for float
    resp_time_list = [
        (
            re.findall(r"[\d\.\d]+", line.split(":")[-1])[0]
            if any([(item in line) for item in msg_response_time])
            and response_util._warning_icon not in line
            else "0"
        )
        for line in re.split("<br />", description_html)
    ]

    resp_time_list = [
        float(item) * 1000 if not item.isdigit() else float(item)
        for item in resp_time_list
    ]

    highest_resp_time = int(max(resp_time_list))

    return highest_resp_time


def custom_log_long_text(
        text, title, icon="", max_chars=100, is_expand=True, color="red", height="250px",
        icon_class="fa-pencil-square-o"
):
    content: str = text.replace(title, "").strip()
    is_content_json = any(
        [
            any([content.startswith("{"), content.endswith("}")]),
            any([content.startswith("["), content.endswith("]")]),
        ]
    )
    if len(text) > max_chars or is_content_json:
        if "curl" in text:
            text.replace("\ncurl", "curl")
        tag_text = "div"
        tag_title = "div"
        if is_expand:
            tag_text = "details"
            tag_title = "summary"
            title = f"{title} <b>(click to expand)</b>"

        textarea = (
            f'<textarea class="copyText" disabled style="width: 100%; height: {height}; resize: vertical; '
            f"color: {color}; padding: 0.75rem 1rem; border: 1px solid rgba(0,0,0,.125); border-radius: 0.25rem; "
            'word-wrap: break-word; margin-top: 3px">'
            f"{content}"
            "</textarea>"
        )
        text = (
            f'''
            <{tag_text} class="textDetails">
                <{tag_title} class="attachment-row">
                    <span class="attachment-row__arrow block__arrow">
                        <span class="angle fa {icon_class} fa-fw fa-lg"></span>
                    </span>
                    <div class="attachment-row__name long-line" style="color: {color}">
                        <span>{icon}</span>{title}
                    </div>
                    <div class="attachment-row__control attachment-row__link">
                        <a class="link copyButton" data-tooltip="Copy">
                            <span class="fa fa-files-o"></span>
                        </a>
                    </div>
                </{tag_title}>
                <div class="attachment-row__preview">
                    <div class="attachment-row__content">
                        <div class="attachment">
                            <div class="attachment__text-container"">
                                {textarea}
                            </div>
                        </div>
                    </div>
                </div>
            </{tag_text}>
            '''
        )
    else:
        text = (
            f'''
            <div>
                <div class="attachment-row">
                    <span class="attachment-row__arrow block__arrow">
                        <span class="angle fa {icon_class} fa-fw fa-lg"></span>
                    </span>
                    <div class="attachment-row__name long-line" style="color: {color}">
                        <span>{icon}</span>{title} {content}
                    </div>
                </div>
            </div>
            '''
        )
    return text


def append_js(log):
    js = """
        <style>
            .descriptionStep .step__title {
                display: flex;
            }
            .descriptionStep.step_expanded .step__title {
                position: sticky;
                top: 0;
                background-color: #e4edfe;
                z-index: 1;
            }
            .descriptionStep .step__name {
                flex: 1;
            }
            .descriptionStep .attachment-row.attachment-row_selected {
                background-color: #fff;
                z-index: 2;
            }
            .step-row__control {
                padding-left: 16px;
                display: inline-block;
            }
            .textFailed .attachment-row_selected>.attachment-row__arrow {
                -webkit-transform: rotate(0deg);
                transform: rotate(0deg);
            }
        </style>
        <script>
            document.querySelectorAll('.descriptionStep').forEach(objStep => {
                let stepFailed = objStep.getElementsByClassName('stepFailed');
                let classExpanded = 'step_expanded';
                if(stepFailed.length > 0) {
                    iconStatus = objStep.querySelector('.iconStatus');
                    iconStatus.classList.remove('fa-check', 'text_status_passed');
                    iconStatus.classList.add('fa-times', 'text_status_failed');
                    objStep.classList.add(classExpanded);
                }

                objStep.querySelector('.step__title').addEventListener('click', () => {
                    objStep.classList.toggle(classExpanded)
                });
            });
            function copyToClipboard(text) {
                const textArea = document.createElement('textarea');
                textArea.value = text;
                document.body.appendChild(textArea);
                textArea.select();
                document.execCommand('copy');
                document.body.removeChild(textArea);
            }
            document.querySelectorAll('.textDetails').forEach(detail => {
                detail.querySelectorAll('.attachment-row').forEach(textDetailRow => {
                    let classSelected = 'attachment-row_selected';
                    if(textDetailRow.tagName == 'DIV') {
                        textDetailRow.classList.add(classSelected);
                    }
                    textDetailRow.addEventListener('click', () => {
                        if (detail.open) {
                            textDetailRow.classList.remove(classSelected);
                        } else {
                            textDetailRow.classList.add(classSelected);
                        }
                    });
                });
                detail.querySelector('a.copyButton').addEventListener('click', () => {
                    detail.open = false;
                    textArea = detail.querySelector('textarea.copyText');
                    copyToClipboard(textArea.textContent)
                });
            });
        </script>
    """
    log.append(js)
