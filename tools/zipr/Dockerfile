FROM git.zephyr-software.com:4567/opensrc/zipr/zipr-bin:latest

RUN sudo apt update -y && sudo apt install -y time

ENTRYPOINT ["bash", "-c", "set -ex; sudo service postgresql start; while ! pg_isready ; do sleep 1 ; done; $0 \"$@\""]