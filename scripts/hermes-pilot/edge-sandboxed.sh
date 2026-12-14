#!/bin/sh
set -eu

# Hermes adds this flag when it detects Docker. This container supplies the
# namespace permissions needed by Edge's own sandbox.
for argument do
    shift
    case "$argument" in
        --no-sandbox|--no-sandbox=*|--disable-setuid-sandbox)
            ;;
        --disable-*-sandbox|--disable-seccomp-filter-sandbox|--no-zygote-sandbox)
            printf '%s\n' 'Edge requires its sandbox.' >&2
            exit 64
            ;;
        *)
            set -- "$@" "$argument"
            ;;
    esac
done

exec /usr/bin/microsoft-edge-stable "$@"
