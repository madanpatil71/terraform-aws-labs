# Terraform Labs on AWS

Hands-on Terraform practice: core HCL, meta-arguments, validation, lifecycle rules, modules and provider configuration.
Built while preparing for the **HashiCorp Terraform Associate (004)** exam. Most labs target AWS `ap-south-1` (Mumbai).

**Stack:** Terraform · AWS provider 6.x · GitHub provider · `local`, `http` and `random` providers · public Terraform Registry modules

## Contents

- [Section 4: Terraform basics](#section-4-terraform-basics)
- [Section 7: Modules](#section-7-modules)
- [Section 8: Security primer](#section-8-security-primer)
- [Module revision labs](#module-revision-labs)
- [How to run a lab](#how-to-run-a-lab)
- [Progress log](PROGRESS.md)

## Section 4: Terraform basics

| Lab | Concept | What it builds |
|---|---|---|
| [first-ec2](Section%204/first-ec2) | provider, resource, variable, output | EC2 instance with a variable instance type; outputs the instance ID |
| [count](Section%204/count) | `count` meta-argument | Two identical EC2 instances |
| [count-index](Section%204/count-index) | `count.index` with a list variable | IAM users `user1` and `user2` from one resource block |
| [conditional-expressions](Section%204/conditional-expressions) | ternary operator with `count` | EC2 instance created only when the environment is `development` |
| [iam-user-datatype](Section%204/iam-user-datatype) | variable type constraints | IAM user whose name variable is typed as `number` |
| [input-variable-validation](Section%204/input-variable-validation) | `validation` block | S3 bucket whose name must be 3–63 characters |
| [precondition and postcondition](Section%204/precondition%20and%20postcondition) | `lifecycle` pre/postconditions | S3 bucket checked before and after creation |
| [check-block](Section%204/check-block) | `check` block with a scoped `http` data source | Health check that a website returns HTTP 200 |
| [moved-block](Section%204/moved-block) | `moved` block refactoring | Renames `aws_instance.first_ec2_terraform` to `aws_instance.web_server` without recreating it |
| [terraform-taint](Section%204/terraform-taint) | forcing replacement (`taint` / `-replace`) | EC2 instance to practise replacement on |
| [terraform-fmt](Section%204/terraform-fmt) | `terraform fmt` | Unformatted config to practise canonical HCL style |
| [terraform-debugging](Section%204/terraform-debugging) | `TF_LOG` / `TF_LOG_PATH` | EC2 config run with debug logging |
| [github-repo](Section%204/github-repo) | non-AWS provider (`integrations/github`) | Public GitHub repository managed as code |
| [cross-reference-attribute](Section%204/cross-reference-attribute) | resource attribute references | _In progress:_ S3 bucket + versioning + object |

## Section 7: Modules

| Lab | Concept | What it builds |
|---|---|---|
| [module/ec2-module](Section%207/module/ec2-module) | public Registry module, pinned `version` | Versioned S3 bucket via `terraform-aws-modules/s3-bucket` 5.17.0 |
| [modules/modules-folder/ec2](Section%207/modules/modules-folder/ec2) | reusable child module, provider version pinning | EC2 module with AMI and instance type as inputs |
| [modules/teams-folder/A](Section%207/modules/teams-folder/A) | calling a local module by relative `source` | Team A's root module consuming the shared EC2 module |

## Section 8: Security primer

| Lab | Concept | What it builds |
|---|---|---|
| [multiple-provider-config](Section%208/security-primer/multiple-provider-config) | provider `alias` | EC2 in Mumbai plus security groups in Singapore and US East from one config |
| [ephemeral-values](Section%208/security-primer/ephemeral-values) | `ephemeral` resources, `sensitive` outputs | _In progress:_ MySQL RDS instance with a generated password |

## Module revision labs

| Lab | Concept | What it builds |
|---|---|---|
| [Terraform-module-revision](Terraform-module-revision) | root vs child module, re-exporting outputs | `dev/` root calls `modules/ec2` and re-exports its `instance_id` |
| [dev](dev) + [modules/file](modules/file) | passing inputs to a child, child defaults | `dev` root passes `env` to a `local_file` module and outputs the file path |

## How to run a lab

Credentials are never stored in code. The AWS provider reads them from the AWS CLI profile, and the GitHub provider from `GITHUB_TOKEN`.

```bash
aws configure                     # once, stores credentials in ~/.aws/credentials
export GITHUB_TOKEN=<token>       # only for the github-repo lab

cd "Section 4/first-ec2"
terraform init
terraform fmt -check
terraform validate
terraform plan
terraform apply
terraform destroy                 # always clean up to avoid AWS charges
```

State files, `.terraform/`, `*.tfvars`, plan files and logs are excluded by [.gitignore](.gitignore).
