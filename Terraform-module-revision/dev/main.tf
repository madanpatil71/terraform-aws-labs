provider "aws" {
  region = "us-east-1" # change to your region
}

module "ec2" {
  source        = "../modules/ec2"
  ami           = "ami-0c55b159cbfafe1f0"
  instance_type = "t2.micro"
}

output "instance_id" {
  value = module.ec2.instance_id
}
