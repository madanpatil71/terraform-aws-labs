resource "local_file" "this" {
  filename = "${path.module}/${var.name}.txt"
  content  = var.content
}
