provider "aws" {
  region = "ap-south-1"
}

provider "aws" {
  alias  = "singapore"
  region = "ap-southeast-1"
}

provider "aws" {
  alias  = "usa"
  region = "us-east-1"
}
resource "aws_instance" "example" {
  ami           = "ami-01a00762f46d584a1"
  instance_type = "t3.micro"
}

resource "aws_security_group" "singapore-sg" {
  provider    = aws.singapore
  name        = "sg in singapore"
  description = "Allow inbound traffic on port 80"
}

resource "aws_security_group" "usa-sg" {
  provider    = aws.usa
  name        = "sg in usa"
  description = "Allow inbound traffic on port 80"
}
