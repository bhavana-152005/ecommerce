import os

# A tiny file can unpack into an enormous picture; refuse anything above 40 megapixels.
os.environ.setdefault("OPENCV_IO_MAX_IMAGE_PIXELS", "40000000")
