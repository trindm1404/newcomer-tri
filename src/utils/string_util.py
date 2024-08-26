import base64
import random
import uuid
from itertools import combinations
from xml.etree import ElementTree

from src.utils import random_util


def decode_base64(data) -> str:
    return base64.b64decode(data).decode("utf-8")


def remove_space_line(string_with_empty_lines) -> str:
    return "\n".join(
        line for line in string_with_empty_lines.split("\n") if line.strip()
    )


def convert_string_to_dict(values: str, regex: str) -> dict:
    res = []
    for value in values.split("\n"):
        if regex in value:
            res.append([i.strip() for i in value.split(regex, 1)])
    return dict(res)


def unique_uuid1():
    return str(uuid.uuid1()).split("-")[0]


def get_content_from_xml_by_conditions(
        content, parent_node_xpath: str, children_node_xpath=None
):
    def _cook_path(node, node_xpath):
        return [node.find(_path).text for _path in node_xpath]

    ele_tree = ElementTree.fromstring(content)
    parent_nodes = ele_tree.findall(parent_node_xpath)
    raw_data = [_cook_path(_node, children_node_xpath) for _node in parent_nodes]
    good_data = [data for data in raw_data if all(data)]
    return good_data


# def get_content_from_xml(content, tags: str):
#     ele_tree = ElementTree.fromstring(content)
#     list_content = []
#     for node in ele_tree.iter():
#         if node.tag == tags and node.text:
#             list_content.append(node.text)
#     return list_content


def get_content_from_xml(content, tags: str, *, check_text=True):
    ele_tree = ElementTree.fromstring(content)
    if not check_text:
        return [node.text for node in ele_tree.iter() if node.tag == tags]
    return [node.text for node in ele_tree.iter() if node.tag == tags and node.text]


def get_list_from_xml(content, /, *, tags: str):
    ele_tree = ElementTree.fromstring(content)
    return [node.text for node in ele_tree.iter() if node.tag == tags]


def string_sample(special_only=False):
    normal_characters = (
        {"normal": "Testing " + random_util.random_word()} if special_only else {}
    )
    return {
        "short": random_util.random_str_by_len(3),
        "vietnamese": "Thử nghiệm " + random_util.random_word(),
        "japanese": "テスト " + random_util.random_word(),
        "emoji": "✅🥳 " + random_util.random_word(),
        "special": r"[@ut0](~!#$%^&*-+=),{|./} ?: <" + random_util.random_word() + ">;",
    } | normal_characters


def generate_samples(value, list_value, pop_single_val=False):
    """
    this function is used to randomly generate a combined sample based on list_value
    EX: value = 0, list_value = [0,1,2] --> 0, 0,2, 0,2,1
    - pop_single_val: remove the input "value" out of the result samples
    """
    random.shuffle(list_value)
    all_samples = []

    for r in range(2, len(list_value) + 1):
        samples = []
        for combination in combinations(list_value, r):
            if value in combination:
                samples.append(",".join(map(str, combination)))

        all_samples.append(samples)

    # randomly sample the result
    result = [str(value)]
    for sublist in all_samples:
        amount = (
            len(sublist) if len(sublist) == 1 else random_util.random_int_min_max(1, 2)
        )
        val = random.sample(sublist, k=amount)
        result.extend(val)

    return result[1 if pop_single_val else None:]


def join_list_as_str(*list_value: any, sep=None) -> str:
    """
    This function is used to join list of values into a string
    :param list_value: input *arg or a list of values
    :param sep: separator string by default is ", "
    :return: a string of values separated by the separator
    """
    sep = sep or ", "
    list_value = list_value if len(list_value) > 1 else list_value[0]
    return sep.join(map(str, list_value))


# Get string between two strings
def get_string_between(text_str: str, start: str, end: str) -> str:
    """
    This function is used to get the string between two strings
    :param text_str: Text string
    :param start: Start string
    :param end: End string
    :return: The string between start and end
    """
    # handle if start and end is not in the string
    if start not in text_str and end not in text_str:
        return text_str

    if start not in text_str:
        return text_str.split(end)[0]

    if end not in text_str:
        return text_str.split(start)[1]

    return text_str.split(start)[1].split(end)[0]


def get_username(emails):
    emails = emails if isinstance(emails, list) else [emails]
    res = [item.split("@")[0] for item in emails]
    return ", ".join(res)


html_codes = (
    ('&', '&amp;'),
    ("'", '&#39;'),
    ('"', '&quot;'),
    ('>', '&gt;'),
    ('<', '&lt;'),
)


def html_encode(s, include_codes=None):
    """
    Returns the ASCII encoded version of the given HTML string.
    """
    include_codes = include_codes or html_codes
    for code in include_codes:
        s = s.replace(code[0], code[1])
    return s


def html_decode(s, include_codes=None):
    """
    Returns the ASCII decoded version of the given HTML string.
    """
    include_codes = include_codes or html_codes
    for code in include_codes:
        s = s.replace(code[1], code[0])
    return s


def dav_title_decode(s, include_codes=None):
    """
    Returns CalDav string decoded version of the given string.
    """
    include_codes = include_codes or [
        (',', r'\,'),
        (';', r'\;'),
    ] + list(html_codes)
    for code in include_codes:
        s = s.replace(code[1], code[0])
    return s
