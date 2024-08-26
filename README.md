# API Test Framework

## Architecture

![api-architecture.png](resources/api-architecture.png)

## Prerequisites

* __Python 3.12__ installed
* __NodeJS__ installed

## 1. Global Installation

* Allure CLI

```bash
npm i allure-commandline -g
```

* ZBar: reading bar codes from various sources, such as video streams, image file,...

```bash
brew install zbar
```

* Mesa-libGL (Linux only): Using for scan qr code image supported for OpenCV Python

```bash linux
yum install mesa-libGL
or sudo dnf install mesa-libGL
```

## 2. Project Installation

* Set up a virtual environment

```bash
python3.12 -m venv venv
```

* Install necessary libraries

```bash
source venv/bin/activate
pip3 install -qr requirements.txt
```

## 3. Quick Run

* Run the test for a single request method in a single module file.

```bash
pytest tests/backend/oauth2/token/test_post.py
```

* Run the test for all request methods in a single test package.

```bash
pytest tests/backend/devicetoken
```

* Run the test matching a keyword.

```bash
pytest tests/backend/oauth2/token -k negative
```

* Run the test and create an allure report.

```bash
pytest tests/backend/devicetoken --alluredir=allure-results
allure serve allure-results
```
