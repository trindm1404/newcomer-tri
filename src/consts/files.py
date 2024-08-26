from src.consts.project import RESOURCES_IMAGES_DIR, RESOURCES_FILES_DIR, RESOURCES_LARGE_IMAGES_DIR

LIMIT_SIZE = 105
CLOSED_LIMIT_SIZE = 100
CHAT_CLOSED_LIMIT_SIZE = 100

FILES = dict(
    png=RESOURCES_IMAGES_DIR / "image.png",
    gif=RESOURCES_IMAGES_DIR / "image.gif",
    jpeg=RESOURCES_IMAGES_DIR / "image.jpeg",
    mp3=RESOURCES_FILES_DIR / "file.mp3",
    mp4=RESOURCES_FILES_DIR / "file.mp4",
    doc=RESOURCES_FILES_DIR / "file.doc",
    docx=RESOURCES_FILES_DIR / "file.docx",
    xls=RESOURCES_FILES_DIR / "file.xls",
    xlsx=RESOURCES_FILES_DIR / "file.xlsx",
    rar=RESOURCES_FILES_DIR / "file.rar",
    ppt=RESOURCES_FILES_DIR / "file.ppt",
    pptx=RESOURCES_FILES_DIR / "file.pptx",
    zip=RESOURCES_FILES_DIR / "file.zip",
    txt=RESOURCES_FILES_DIR / "file.txt",
    pdf=RESOURCES_FILES_DIR / "file.pdf",
)

MIME_TYPE = dict(
    png="image/png",
    gif="image/gif",
    jpg="image/jpeg",
    jpeg="image/jpeg",
    mp3="audio/mpeg",
    mp4="video/mp4",
    doc="application/msword",
    docx="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    xls="application/vnd.ms-excel",
    xlsx="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    rar="application/x-rar-compressed",
    ppt="application/vnd.ms-powerpoint",
    pptx="application/vnd.openxmlformats-officedocument.presentationml.presentation",
    zip="application/zip",
    txt="text/plain",
    pdf="application/pdf",
)

THUMBNAILS_FILES = dict(
    mp3="audio.png",
    mp4="video.png",
    doc="doc.png",
    docx="docx.png",
    xls="xls.png",
    xlsx="xlsx.png",
    rar="rar.png",
    ppt="ppt.png",
    pptx="pptx.png",
    zip="zip.png",
    txt="text.png",
    pdf="pdf.png",
    application="application.png",
    unknown="unknown.png",
    gif="thumb.gif",
    png="thumb.png",
    jpeg="thumb.jpeg"
)

LARGE_FILES = dict(
    file5MB=RESOURCES_LARGE_IMAGES_DIR / "file5MB.jpg",
    file10MB=RESOURCES_LARGE_IMAGES_DIR / "file10MB.jpg",
    file20MB=RESOURCES_LARGE_IMAGES_DIR / "file20MB.png",
    file50MB=RESOURCES_LARGE_IMAGES_DIR / "file50MB.jpg",
    file90MB=RESOURCES_LARGE_IMAGES_DIR / "file90MB.mp4",
)
