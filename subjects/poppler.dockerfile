FROM ubuntu:20.04

RUN apt update -y\
    && DEBIAN_FRONTEND=noninteractive\
        apt install -y build-essential cmake git libboost-dev libcairo-dev liblcms2-dev libjpeg-dev libfontconfig-dev libfreetype6-dev libgtk-3-dev libopenjp2-7-dev libtiff-dev qt5-default

# Compile with clang too
RUN apt install -y clang

RUN git clone https://gitlab.freedesktop.org/poppler/test /test
# current master, update in sync with poppler "main" repo
RUN git -C /test checkout 466b4e791dc02ede85898124a99024264f2290d5

COPY . /poppler
RUN mkdir /poppler/build

