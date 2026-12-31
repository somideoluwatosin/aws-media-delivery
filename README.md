# AWS Secure Media Delivery

![ci](https://github.com/somideoluwatosin/aws-media-delivery/actions/workflows/ci.yml/badge.svg)

A serverless platform for storing and sharing private media on AWS. Files sit in a **fully private S3 bucket** and are only ever reached through **short-lived signed URLs**: presigned S3 URLs to upload, and **CloudFront signed URLs** to view. All infrastructure is defined in **Terraform** and protected by a **monthly budget alarm**.

## Architecture

```mermaid
flowchart LR
  U[Admin user] -->|sign in| C[Cognito user pool]
  U -->|JWT| A[API Gateway HTTP API]
  A -->|JWT authorizer| L[Lambda - Python]
  L -->|presigned PUT URL| U
  U -->|upload directly| S[(S3 bucket - private)]
  L -->|read signing key| P[SSM Parameter Store - encrypted]
  L -->|CloudFront signed URL| U
  U -->|view with signature| CF[CloudFront]
  CF -->|Origin Access Control| S
  B[AWS Budgets] -.->|email alert| U
```

## How it works

| Step | What happens |
|---|---|
| Sign in | Admin users sign in with Amazon Cognito (no public sign-ups). API Gateway checks the JWT on every request. |
| Upload | `POST /uploads` checks the file type and size, then returns a **presigned S3 URL valid for 5 minutes**. The browser uploads straight to S3, so large files never pass through Lambda. |
| View | `GET /media` lists files with a **CloudFront signed URL valid for 15 minutes** each, signed with an RSA key held in SSM Parameter Store. |
| Delete | `DELETE /media/{id}` removes a file. |

## Security

- S3 Block Public Access on, bucket owner enforced, encryption at rest
- Only this CloudFront distribution can read the bucket (Origin Access Control and a bucket policy scoped to its ARN)
- CloudFront refuses any request without a valid signature (trusted key group)
- Lambda IAM role is least-privilege: only the `media/` prefix of one bucket and one SSM parameter
- File type allow-list, 100 MB limit, safe file names, path-traversal checks
- API throttling, plus a monthly **AWS Budgets** alert at 80% of actual and 100% of forecast spend

## Tests and CI

GitHub Actions runs on every push:

- **Unit tests** with `pytest`, with AWS mocked by `moto`: uploads, validation, signed URL generation (verified against the public key), listing, deleting and path traversal
- **Terraform** `fmt -check`, `init` and `validate`

## Deploy

Requires an AWS account, the AWS CLI signed in, Terraform and Python 3.12.

```bash
./scripts/build_lambda.sh                 # package the Lambda with Linux dependencies
cd infra
cp terraform.tfvars.example terraform.tfvars   # set budget_email
terraform init
terraform plan
terraform apply
# create an admin user
aws cognito-idp admin-create-user --user-pool-id <user_pool_id> --username you@example.com
```

Tear everything down with `terraform destroy`.

## Tech

AWS (S3, CloudFront, Lambda, API Gateway, Cognito, IAM, SSM Parameter Store, CloudWatch, Budgets) · Terraform · Python · pytest · moto · GitHub Actions

## Next steps

- Web dashboard (TypeScript) for sign-in, upload and browsing
- Remote Terraform state in S3 with locking
- Deploy from GitHub Actions using OIDC, with no stored AWS keys
