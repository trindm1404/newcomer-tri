from src.consts.project import ROOT_DIR

path = ROOT_DIR


def duration_format(total_seconds):
    hours = total_seconds // 3600
    minutes = total_seconds // 60
    seconds = total_seconds - (minutes * 60)
    if hours:
        duration = f"{hours}h {minutes}m {seconds}s"
    elif not hours and minutes:
        duration = f"{minutes}m {seconds}s"
    else:
        duration = f"{seconds}s"
    return duration


def test_summary(logger):
    lines = get_allure_link()
    logger.info(f"Worker List ({len(lines)} items total)")
    logger.info("-" * 20)
    for i in range(len(lines)):
        line = repr(lines[i]).replace("'", "").replace("\\n", "")
        logger.info(rf'{i + 1}/ <a href="{line}">{line}</a>')


def get_allure_link():
    with open(path / "allure-link.txt") as f:
        return f.readlines()
