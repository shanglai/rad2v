#!/bin/bash
# Checks the VM's bucket rights with the JSON API: create must work, list/read/delete must be refused.
B=${RAD2V_BUCKET:?set RAD2V_BUCKET to the name of the bucket}
O=p1/probe/vm-write-check.txt
T=$(curl -s -H "Metadata-Flavor: Google" http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token | python3 -c 'import json,sys;print(json.load(sys.stdin)["access_token"])')
echo "CREATE $(curl -s -o /dev/null -w '%{http_code}' -X POST -H "Authorization: Bearer $T" -H 'Content-Type: text/plain' --data-binary 'write-only check' "https://storage.googleapis.com/upload/storage/v1/b/$B/o?uploadType=media&name=p1%2Fprobe%2Fvm-write-check.txt")"
echo "LIST $(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $T" "https://storage.googleapis.com/storage/v1/b/$B/o")"
echo "READ $(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $T" "https://storage.googleapis.com/storage/v1/b/$B/o/p1%2Fprobe%2Fvm-write-check.txt?alt=media")"
echo "DELETE $(curl -s -o /dev/null -w '%{http_code}' -X DELETE -H "Authorization: Bearer $T" "https://storage.googleapis.com/storage/v1/b/$B/o/p1%2Fprobe%2Fvm-write-check.txt")"
echo "OVERWRITE $(curl -s -o /dev/null -w '%{http_code}' -X POST -H "Authorization: Bearer $T" -H 'Content-Type: text/plain' --data-binary 'again' "https://storage.googleapis.com/upload/storage/v1/b/$B/o?uploadType=media&name=p1%2Fprobe%2Fvm-write-check.txt")"
