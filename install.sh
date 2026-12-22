#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

cat <<'EOF'

Welcome to Manx-Reg-Rag!

                                .#@@@@@@@@#::.
                               .@@@@@@@@@@@@@@@#::.     ..##
                               .@@@@@@@@@@@@@@@@@@@@###:....
                               #@@@@@@:.:::::#####@@@@@.
##.      .....:::             .@@@@@@#            @@@@#
..:::##@@@@@@@@#:             #@@@@@@:           .@@@#
    .@@@@@##:.               .@@@@@@@.           .@@#
     :@@@@.                  #@@@@@@@             @#
     .@@@@@.                .@@@@@@@#
      @@@@@#              .:@@@@@@@@#
      #@@@@@#        ..:#@@@@@@@@@@@@:
      .@@@@@@#  .::#@@@@@@@@@@@@@@@@@@#:
       #@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@:.
        #@@@@@@@@@@@@@@@@##::..::#@@@@@@@@@#.
         :@@@@@@@@##::..          .:@@@@@@@@@#:
          .####:.                    .#@@@@@@@@@#:
                                        :#@@@@@@@@#
                                          :@@@@@@@:
                                        .#@@@@@@@.
                            .          :@@@@@@@@.
                           .#@#:.    .#@@@@@@#:
                             :@@@@#.:@@@@@@#.
                              .#@@@@@@@@#.
                                .#@@@#.
                                  .##
                                   #:
                                  .@:

This is a solo developer project that is source-available and free for internal
use under PolyForm Internal Use License 1.0.0. It uses an agentic AI harness to
give the Isle of Man financial services community a new tool for researching
relevant legislation and guidance, and a way to get involved in the fast
evolving field of AI beyond yet another boring Copilot plugin.

The standard disclaimer section:

- This is not legal or regulatory advice, and the project is not affiliated
  with or endorsed by the Isle of Man Financial Services Authority or any
  other organisation.
- RAG reduces the risk of hallucinations but doesn't remove it. Always check
  the answers, using the citations to find the relevant legislation and
  guidance.
- Your questions are sent to OpenAI to be answered. Don't paste in client
  names or personal data.
- There is no login. Never expose the app on an open port: exposed ports are
  found by scanners within minutes, and anyone who finds it can use it and
  spend your API credit. To publish it online, use a Cloudflare tunnel with
  Cloudflare Access set up.

Follow the install guidance closely, and only change options and variables you
fully understand. You are choosing to run this code on your machine knowing the
risks.

Please make sure you have read the documentation and...
Don't forget to update your TRA!

EOF

read -rp "Have you installed Docker? (y/n) " answer_docker

if [ "$answer_docker" != "y" ] && [ "$answer_docker" != "Y" ]; then
  echo "Please install Docker first: <Link to install guide>"
  # TODO: add link to install guide
  exit 1
fi

read -rp "Have you set up a .env file with a valid OpenAI API key? (y/n) " answer_env

if [ "$answer_env" != "y" ] && [ "$answer_env" != "Y" ]; then
  echo "Copy .env.example to .env, add your OpenAI API key, then run this again."
  exit 1
fi

echo "---Starting Install---"
echo "This runs a full installation automatically and can take a while."
echo "Please leave it running. If it does get interrupted, just run it again."
sleep 2

echo "---Building Docker images---"
docker compose build

echo "---Building Document Database---"
echo "This is the longest step. It downloads the AI search models (about 1.5GB)"
echo "and then builds the database the agent uses to answer questions."
sleep 2
MRR_PYTHON=container bash mrr.sh embed

echo "---Set Up Complete---"
echo "The installation has been successful and you can now access the app."
echo "Open your browser and visit http://localhost:8000"
echo "The launch process can take a few moments so please refresh the page"
echo "if the app isn't working straight away."
echo ""

ip_address=$(hostname -I 2>/dev/null | cut -d' ' -f1 || true)

if [ -n "$ip_address" ]; then
  echo "If you made it accessible on the local network, others on the network"
  echo "can also use the app at http://$ip_address:8000"
else
  echo "If you made it accessible on the local network, others on the network"
  echo "can also use the app at http://<your IP address>:8000"
fi

echo "If your network handles its own DNS, please contact the system admin"
echo "to set a DNS name for the app to use"
echo "---Installation Complete---"
echo "Please enjoy the app and feedback is welcomed at <email>"
# TODO: add mrr email
