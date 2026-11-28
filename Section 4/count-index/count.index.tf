variable "username" {
    type        = list
    default     = ["user1", "user2"]
    description = "This variable is used to create IAM user"
}

resource "aws_iam_user" "dev_user" {
    name = var.username[count.index]
    count = 2

}

