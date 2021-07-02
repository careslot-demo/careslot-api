#!/bin/bash
# CareSlot deploy script - run this from your laptop
# usage: ./deploy.sh
# needs careslot_prod.pem in ~/.ssh (see the release runbook)

SERVER=203.0.113.24
KEY=~/.ssh/careslot_prod.pem

echo "Deploying CareSlot to $SERVER ..."

ssh -i $KEY -o StrictHostKeyChecking=no ubuntu@$SERVER << 'EOF'
  cd /home/ubuntu/careslot-api
  git pull origin master
  source venv/bin/activate
  pip install -r requirements.txt
  sudo systemctl restart careslot
  echo "done"
EOF

echo "Deployed. Check logs with: sudo journalctl -u careslot -f"
