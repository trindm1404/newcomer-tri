import json
import pathlib
import shutil
import sqlite3
from contextlib import closing
from datetime import datetime

import numpy as np
import pytest

from src import consts
from src.consts import project

path_merged_benchmark_database = ""
if not pathlib.Path.is_dir(project.BENCHMARK_DIR):
    pytest.fail("Can not found .benchmark directory")
else:
    path_merged_benchmark_database = project.BENCHMARK_DIR / ".merged"
    if not pathlib.Path.is_dir(path_merged_benchmark_database):
        pathlib.Path.mkdir(path_merged_benchmark_database)


@pytest.fixture(scope="session")
def database_attributes(res_yaml):
    databases = res_yaml["databases"]
    return databases["name"], databases["attributes"]


@pytest.fixture(scope="session")
def merge_database(database_attributes):
    name_glob, table_attr = database_attributes

    time_database = datetime.now().strftime("%d%m%H%M%S")
    name_database = f"{name_glob}-{time_database}.db"
    path_all_benchmark = path_merged_benchmark_database / name_database

    # Create database if not exists and insert all data to database benchmark
    with closing(sqlite3.connect(path_all_benchmark)) as connection:
        rows_attr = ",".join(f"{k} {v}" for k, v in table_attr.items())

        cursor = connection.cursor()
        cursor.execute(f"CREATE TABLE IF NOT EXISTS benchmark({rows_attr});")

        # Fetch all database and insert to database benchmark
        attr_keys = ",".join(table_attr.keys())
        values = ",".join("?" for _ in table_attr.keys())
        for database in consts.project.BENCHMARK_DIR.glob("*.db"):
            with closing(sqlite3.connect(database)) as _connection:
                _cursor = _connection.cursor()
                rows = _cursor.execute(f"SELECT * FROM {name_glob}").fetchall()
                # Insert all child-data to database
                for row in rows:
                    cursor.execute(
                        f"INSERT INTO {name_glob}({attr_keys}) VALUES ({values})",
                        row,
                    )
                connection.commit()

        yield connection

    shutil.rmtree(path_merged_benchmark_database)


@pytest.fixture(scope="package")
def query_all_url_and_make_collections(database_attributes, merge_database):
    database_name, *_ = database_attributes
    sql = f"SELECT method,uri FROM {database_name} ORDER BY uri asc;"
    cursor = merge_database.cursor()
    urls = cursor.execute(sql).fetchall()
    return {
        " ".join(url): dict(
            count_response_time=0, response_time=[], min=0, max=0, avg=0, percentiles=[]
        )
        for url in urls
    }


@pytest.fixture(scope="module")
def query_and_analyse_database(
        database_attributes, merge_database, query_all_url_and_make_collections
):
    database_name, *_ = database_attributes
    cursor = merge_database.cursor()
    sql = f"SELECT method,uri,response_time FROM {database_name} ORDER BY uri asc;"
    rows = cursor.execute(sql).fetchall()
    collections = query_all_url_and_make_collections

    # Added response time
    for method, uri, response_time in rows:
        collections[" ".join((method, uri))]["response_time"].append(response_time)

    for collection in collections:
        collection = collections[collection]
        response_time = sorted(
            [round(time, ndigits=3) for time in collection["response_time"]]
        )
        collection["response_time"] = response_time  # assign again to report
        collection["count_response_time"] = len(response_time)
        collection["min"] = np.min(response_time)
        collection["max"] = np.max(response_time)
        collection["avg"] = round(np.average(response_time), ndigits=3)

        percentiles = (50, 75, 80, 90, 95, 99)
        for percentile in percentiles:
            result = np.percentile(response_time, percentile, method="nearest")
            index_result = response_time.index(result) + 1
            collection["percentiles"].append(
                {f"{percentile}th": round(result, ndigits=3), "index": index_result}
            )

    return collections


def test_analyse_database(logger, query_and_analyse_database):
    logger.info(json.dumps(query_and_analyse_database, indent=2))


def test_report_csv_min_max(query_and_analyse_database):
    collections = query_and_analyse_database
    with open(consts.project.BENCHMARK_DIR / "result_min_max.csv", "w+") as _f:
        _f.write("API name:min:max:avg\n")  # Write headers
        for key in collections.keys():
            avoid_export = "https calendarserver.php addressbookserver.php /v3.2.0".split()
            if any(avoid for avoid in avoid_export if avoid in key):
                continue

            _f.write(
                f"{key}"
                f":{collections[key]['min']}"
                f":{collections[key]['max']}"
                f":{collections[key]['avg']}\n"
            )


def test_report_csv(query_and_analyse_database):
    collections = query_and_analyse_database
    with open(consts.project.BENCHMARK_DIR / "result.csv", "w+") as _f:
        for key in collections.keys():
            _f.write(f"{key}\n")
            for collection in collections[key].keys():
                match collection:
                    case "percentiles":
                        _f.write(":percentiles\n")
                        for percentile in collections[key][collection]:
                            for kth in percentile.keys():
                                _f.write(f"::{kth}:{percentile[kth]}\n")
                    case "response_time":
                        values = ";".join(
                            map(lambda k: str(k), collections[key][collection])
                        )
                        _f.write(
                            ":{collection}:{values}\n".format(
                                collection=collection, values=values
                            )
                        )
                    case _:
                        values = collections[key][collection]
                        _f.write(
                            ":{collection}:{values}\n".format(
                                collection=collection, values=values
                            )
                        )
