# TaskFlow — Python Flask deployment project

A small, responsive task-management web app built with **Python + Flask + SQLite**. It includes a clean dashboard, create/update/delete task actions, sample data, and a health endpoint. It is packaged for **AWS CodeBuild + AWS CodeDeploy to an EC2 Linux instance**.

## 1. Run locally

Requires Python 3.10+.

```bash
python3 -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`. Health check: `http://127.0.0.1:5000/health`.

For a production-like local run:

```bash
gunicorn --workers 2 --bind 0.0.0.0:5000 app:app
```

The SQLite database is created automatically at `instance/taskflow.db`. It is not committed to the repository.

## 2. AWS deployment architecture

GitHub source → CodeBuild (buildspec.yml) → CodePipeline artifact → CodeDeploy → EC2 instance → Gunicorn/Flask on port 5000.

This project contains:
- `buildspec.yml` — CodeBuild build instructions and artifact definition.
- `appspec.yml` — CodeDeploy file copy and lifecycle hooks.
- `scripts/` — stop, install dependencies, start, and validate the service.
- `systemd` service — keeps the Flask app running after deployment and reboot.

## 3. EC2 prerequisites

Recommended for a first lab:
- Amazon Linux 2023 EC2 instance (Ubuntu can also work with the included install script).
- Attach an IAM instance profile that allows the instance to communicate with CodeDeploy (commonly the `AmazonEC2RoleforAWSCodeDeploy` managed policy, or a least-privilege equivalent).
- Install and start the CodeDeploy agent for your EC2 operating system and Region using the current AWS documentation.
- Ensure the instance can reach package repositories and AWS endpoints (internet/NAT or suitable VPC endpoints).
- Security group: allow SSH (your IP) if needed and TCP **5000** from your test client. For a real public deployment, put Nginx/ALB in front and expose HTTPS 443 rather than opening the app port broadly.
- The scripts assume the default `ec2-user` on Amazon Linux; they fall back to `ubuntu` if that user exists instead.

## 4. CodeBuild configuration

Create a CodeBuild project:
- Source: your GitHub repository (or connect it through CodePipeline).
- Environment: managed Linux image with **Python 3.11** support.
- Buildspec: use `buildspec.yml` from the repository root.
- Artifacts: for CodePipeline, choose **CodePipeline** as the artifact type. If creating a standalone build, configure an S3 artifact bucket.
- The buildspec compiles the Python file and packages the source tree; it does not need AWS credentials inside the build container for this simple app.

## 5. CodeDeploy configuration

Create an EC2/on-premises CodeDeploy application and a deployment group:
- Compute platform: EC2/On-Premises.
- Deployment group: select your EC2 instance by tag.
- Service role: an IAM role with the AWS CodeDeploy service permissions (for example, `AWSCodeDeployRole` or a least-privilege equivalent).
- Deployment type: in-place is simplest for this lab.
- Revision: the ZIP artifact from CodeBuild/CodePipeline. The root of the revision must contain `appspec.yml`, `app.py`, `requirements.txt`, `templates/`, `static/`, and `scripts/`.

## 6. CodePipeline (recommended)

Create a pipeline with:
1. Source: GitHub connection.
2. Build: the CodeBuild project above.
3. Deploy: CodeDeploy application + deployment group.

Push a change to GitHub to trigger the pipeline. In CodeDeploy, inspect the deployment lifecycle events if a hook fails.

## 7. Verify on EC2

After deployment:

```bash
sudo systemctl status taskflow
curl http://127.0.0.1:5000/health
```

Then browse to `http://EC2-PUBLIC-IP:5000` if your security group allows your client IP to reach port 5000.

Useful logs:

```bash
sudo journalctl -u taskflow -n 100 --no-pager
sudo tail -n 100 /var/log/aws/codedeploy-agent/codedeploy-agent.log
```

## 8. Important notes

- The app uses SQLite for a learning/demo deployment. For a multi-instance or production application, use RDS or another managed database.
- The database is stored under `/opt/taskflow/instance/`. The deployment script does not delete that directory, so task data should remain across in-place deployments. Back it up before replacing or terminating the EC2 instance.
- Change `SECRET_KEY` in `/etc/systemd/system/taskflow.service` to a long random value before using beyond a lab.
- The app binds to port 5000. Do not expose the Flask/Gunicorn port to the entire internet for production.
- This is a runnable starter project, not a hardened production service. Add HTTPS, a reverse proxy/load balancer, monitoring, backups, and secrets management for production.

## Project structure

```text
taskflow-python-app/
├── app.py
├── requirements.txt
├── Procfile
├── buildspec.yml
├── appspec.yml
├── README.md
├── templates/
│   └── index.html
├── static/
│   └── style.css
└── scripts/
    ├── before_install.sh
    ├── after_install.sh
    ├── start_server.sh
    └── validate_service.sh
```
