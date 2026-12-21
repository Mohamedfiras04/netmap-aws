# NETMAP — Network Scanner

A self-hosted web application that discovers devices on a local network and shows
them on a live dashboard. A lightweight agent runs on the user's machine, scans
the local network every minute, detects open ports per device, and reports the
results to a Flask backend over a token-authenticated API.

Built as a full-stack + cloud project and deployed on **AWS** with a
highly-available, auto-scaling architecture.

---

## Features

- **User accounts** — registration and login with hashed passwords (Werkzeug
  `scrypt`) and signed session cookies.
- **Per-user isolation** — every user only sees the devices reported by their own
  agent, matched through a secret API token.
- **Live dashboard** — discovered devices shown on an animated radar, with device
  count, total open ports and last-scan time; auto-refreshes every 60 seconds.
- **Port scan view** — open ports and detected services for any device.
- **One-click agent** — the dashboard builds a personalised agent `.zip` that
  already contains the user's token and server address.

---

## How it works

```
[ Agent on user's PC ]  --scans local /24, checks ports-->  POST /api/upload (X-Token)
                                                                   |
                                                                   v
                                               [ Flask backend ] --stores per user--> [ SQL database ]
                                                                   |
                                                       [ Web dashboard + radar ]
```

1. The user registers, logs in and downloads the agent from the dashboard.
2. The agent determines its own `/24` network, pings every host, resolves
   hostnames and checks open ports (threaded).
3. It sends the results to `/api/upload` with the user's token in the `X-Token`
   header; the backend replaces that user's device list with the new scan.
4. The dashboard renders the devices and their open ports.

---

## Tech stack

- **Backend:** Python, Flask, Jinja2, Werkzeug (password hashing)
- **Agent:** Python (sockets, `subprocess` ping, `ThreadPoolExecutor`, `requests`)
- **Database:** SQL — SQLite for local development, **Amazon RDS (MySQL)** in production
- **Server:** Gunicorn behind systemd (auto-start on boot)

---

## Cloud architecture (AWS)

Deployed for high availability and automatic scaling:

```
                 Internet
                    |
          Application Load Balancer        (HTTP :80, spread over 2 AZs)
                    |
            Target Group  (health check /login)
                    |
            Auto Scaling Group              (Launch Template -> golden AMI)
             /                \
      EC2 instance        EC2 instance      (Flask + Gunicorn via systemd)
             \                /
            Amazon RDS (MySQL)              (private subnets, isolated)
```

- **VPC** with public subnets (web tier) and private subnets (database tier).
- **Application Load Balancer** distributes traffic across instances in multiple
  Availability Zones.
- **Auto Scaling Group** keeps the fleet healthy and scales on CPU; new instances
  are launched from a **golden AMI** via a **Launch Template**.
- **Amazon RDS (MySQL)** runs in private subnets, reachable only from the web tier
  through security groups (least privilege).
- **Security Groups** restrict traffic: ALB → port 80 from anywhere, instances →
  app port only from the ALB, database → MySQL port only from the instances.

---

## Run locally

```bash
git clone https://github.com/Mohamedfiras04/netmap-aws.git
cd netmap-aws

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

python app.py                   # starts on http://localhost:5000
```

Then open `http://localhost:5000`, register an account, download the agent,
unzip it and run `START-netmap.bat` (Windows) to start scanning.

> **Note:** Only scan networks you own or are authorised to scan.

---

## Project structure

```
app.py              Flask backend (auth, dashboard, agent API, agent download)
datenbank.py        Database connection and table setup
agent.py            The scanning agent that runs on the user's machine
scan/               Network discovery and port-scanning logic
templates/          Web UI (login, register, dashboard, port scan)
requirements.txt    Python dependencies
```

---

## Author

**Mohamed Firas Charfeddine** — B.Sc. Informatik, TU Dortmund

## License

Released under the [MIT License](LICENSE).
