#!/bin/sh
# Run inside the frappe-bench folder; paste the output into the README.
for app in frappe helpdesk telephony; do
  echo "$app: $(git -C apps/$app describe --tags --always) commit $(git -C apps/$app rev-parse HEAD)"
done
