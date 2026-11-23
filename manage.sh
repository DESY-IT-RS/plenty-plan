#!/usr/bin/env bash

set -o errexit
#set -o nounset
set -o pipefail
set -o xtrace


cd "$(dirname "$0")"

source manage.env


deploy() {
	rsync -av --exclude-from=rsync.exclude ./ "$target_user"@"$target_host":"$target_path"

	ssh "$target_user"@"$target_host" <<- EOF
	  cd $target_path;
	  if [ ! -d "env" ]; then
		python -m venv env
	  fi
	  . env/bin/activate
	  pip install -e .[dev]
	  systemctl start plenty-plan.service
	EOF
}


if [ -z "$1" ]; then
  echo "usage: $USAGE"
  exit 0
else

  if [ "$1" == "deploy" ]; then
	  deploy
  else
    echo "usage: $USAGE"
  fi
fi

shift
