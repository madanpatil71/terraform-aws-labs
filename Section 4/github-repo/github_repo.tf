terraform {
  required_providers {
    github = {
      source  = "integrations/github"
      version = "~> 6.0"
    }
  }
}

provider "github" {
}


resource "github_repository" "dianpainyt" {
  name      = "example"
  visibility = "public"
}
