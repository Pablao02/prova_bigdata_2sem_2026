variable "bucket_name" {
  description = "Nome do bucket privado do data lake"
  type        = string
}

variable "create_bucket" {
  description = "false para usar um bucket existente"
  type        = bool
  default     = true
}

variable "database_name" {
  description = "Banco no Glue Data Catalog"
  type        = string
  default     = "mercadofacil"
}
