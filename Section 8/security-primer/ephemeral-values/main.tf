provider "aws" {
    region = "ap-south-1" 
}

ephemeral "random_password" "db_password" {
    length           = 16
    special          = true
    override_special = "!#$%&*()-_=+[]{}<>:?"
}

resource "aws_db_instance" "example" {
    allocated_storage    = 20
    engine               = "mysql"
    engine_version       = "8.0"
    instance_class       = "db.t3.micro"
    db_name              = "mydb"
    username             = "admin"
    password             = random_password.db_password.result
    parameter_group_name = "default.mysql8.0"
    skip_final_snapshot  = true

}

output "db_password" {
    value     = random_password.db_password.result
    sensitive = true
}