#!/bin/sh
set -e

chown -R resso:resso /app/data

exec gosu resso "$@"
