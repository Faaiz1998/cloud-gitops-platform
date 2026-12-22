variable "region" {
  type    = string
  default = "ap-south-1"
}

variable "my_ip_cidr" {
  type        = string
  description = "Your public IP with /32"
}


variable "public_key_path" {
  type    = string
  default = "~/.ssh/cloud-gitops.pub"
}
