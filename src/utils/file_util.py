import codecs
import math
import os
import pathlib
import random

from PIL import Image, ImageDraw

from src.consts.files import FILES, MIME_TYPE
from src.consts.project import RESOURCES_DIR
from src.obj.project_data import ProjectData


def delete_file(file_path):
    if os.path.exists(file_path):
        os.remove(file_path)


def delete_files_wildcard(folder_path, *, end_with_pattern):
    for subdir, dirs, files in os.walk(folder_path):
        for file in files:
            if file.endswith(end_with_pattern):
                delete_file(os.path.join(subdir, file))


def read_properties_file(file_path) -> dict:
    separator = "="
    keys = {}
    with open(file_path, "r", encoding="utf8") as data:
        for line in data:
            if separator in line:
                # Find the name and value by splitting the string
                name, value = line.split(separator, 1)

                # Assign key value pair to dict
                # strip() removes white space from the ends of strings
                keys[name.strip()] = value.strip()
    return keys


def write_properties_file(file_path, key: str, value, keep_existing_keys=True):
    if keep_existing_keys:
        keys = read_properties_file(file_path)
        with open(file_path, "w", encoding="utf8") as data:
            for item in keys:
                if item == key:
                    item += "=%s" % str(value) + "\n"
                else:
                    item += "=%s\n" % keys[item]
                data.writelines(item)
            if key not in keys:
                data.writelines("%s=%s" % (key, value))
    else:
        with open(file_path, "w", encoding="utf8") as data:
            data.writelines("%s=%s" % (key, value))


def read_file(file_path) -> str:
    with open(file_path, "r", encoding="utf8") as my_file:
        return my_file.read()


def read_file_html(file_path):
    file = codecs.open(file_path, "r")
    ProjectData.pre_data.opened_files.append(file)
    return file.read()


def is_file_exist(file_path):
    return os.path.exists(file_path)


def get_file_name(file_path):
    return os.path.basename(file_path)


def get_file_ext(file_path):
    filename = get_file_name(file_path)
    return filename.split(".")[-1]


def get_mime_type(file_path=None, file_data=None):
    ext = get_file_ext(file_path) if file_path else file_data["ext"]
    return MIME_TYPE.get(ext, "application/octet-stream")


def random_file(amount=1, get_list=False):
    file_path = random.sample(list(FILES.values()), amount)
    return file_path if get_list else file_path[0] if amount == 1 else file_path


def get_image_size(image_path):
    with Image.open(image_path) as img:
        width, height = img.size
    return width, height


def create_image(filename, target_size_mb=1):
    path = f"{pathlib.Path().resolve()}/{filename}"
    total_bytes = target_size_mb * 10 * 1024 * 1024  # 5MB
    bytes_per_pixel = 3  # RGB
    total_pixels = total_bytes // bytes_per_pixel
    size = int(math.sqrt(total_pixels))
    size = (size, size)
    image = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle([50, 50, size[0] - 50, size[1] - 50], outline="red", width=10)
    draw.line((0, 0, size[0], size[1]), fill="blue", width=5)
    draw.ellipse([size[0] // 4, size[1] // 4, 3 * size[0] // 4, 3 * size[1] // 4], outline="green", width=5)
    pixels = []
    for i in range(size[0]):
        for j in range(size[1]):
            pixels.append((i % 256, j % 256, (i * j) % 256))
    image.putdata(pixels)
    image.save(path)
    return path


def find_file_path(file_name, search_path="/"):
    root_path = str(RESOURCES_DIR) + search_path
    print("search_path", root_path)
    for root, dirs, files in os.walk(root_path):
        if file_name in files:
            return os.path.join(root, file_name)
    return None
