#!/usr/bin/env bash
# Adapted from https://github.com/nyrahul/wisecow; supports configurable runtime
# paths and ports, and removes its FIFO when the server exits.

SRVPORT="${SRVPORT:-4499}"
RSPFILE="${RSPFILE:-/tmp/response}"

rm -f "$RSPFILE"
mkfifo "$RSPFILE"
trap 'rm -f "$RSPFILE"' EXIT

get_api() {
    read -r line
    echo "$line"
}

handleRequest() {
    get_api
    mod=$(fortune)

    cat <<EOF > "$RSPFILE"
HTTP/1.1 200 OK
Content-Type: text/html; charset=UTF-8
Connection: close

<html>
<body>
<pre>
$(cowsay "$mod")
</pre>
</body>
</html>
EOF
}

prerequisites() {
    command -v cowsay >/dev/null 2>&1 &&
    command -v fortune >/dev/null 2>&1 ||
    {
        echo "Install prerequisites."
        exit 1
    }
}

main() {
    prerequisites
    echo "Wisecow server running on port=$SRVPORT..."

    while true; do
        cat "$RSPFILE" | nc -lN "$SRVPORT" | handleRequest
        sleep 0.01
    done
}

main
