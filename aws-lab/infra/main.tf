terraform {
  required_version = ">= 1.5"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "5.31.0"
    }
  }
}

provider "aws" {
  region = "us-east-1"
}

data "aws_iam_role" "lab" {
  name = "LabRole"
}

# create_bucket = false usa um bucket que ja existe (criacao bloqueada na conta)
resource "aws_s3_bucket" "lake" {
  count  = var.create_bucket ? 1 : 0
  bucket = var.bucket_name
}

resource "aws_s3_bucket_public_access_block" "lake" {
  count                   = var.create_bucket ? 1 : 0
  bucket                  = aws_s3_bucket.lake[0].id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_object" "job" {
  bucket     = var.bucket_name
  key        = "scripts/job.py"
  source     = "${path.module}/../job/job.py"
  etag       = filemd5("${path.module}/../job/job.py")
  depends_on = [aws_s3_bucket.lake]
}

resource "aws_glue_catalog_database" "lake" {
  name = var.database_name
}

resource "aws_glue_job" "lake" {
  name              = "mercadofacil-lakehouse"
  role_arn          = data.aws_iam_role.lab.arn
  glue_version      = "4.0"
  worker_type       = "G.1X"
  number_of_workers = 2
  timeout           = 30
  max_retries       = 0

  command {
    name            = "glueetl"
    python_version  = "3"
    script_location = "s3://${var.bucket_name}/${aws_s3_object.job.key}"
  }

  default_arguments = {
    "--events"   = "s3://${var.bucket_name}/raw/events/"
    "--products" = "s3://${var.bucket_name}/raw/products/"
    "--output"   = "s3://${var.bucket_name}"
  }
}

resource "aws_glue_crawler" "gold" {
  name          = "mercadofacil-gold"
  role          = data.aws_iam_role.lab.arn
  database_name = aws_glue_catalog_database.lake.name

  s3_target {
    path = "s3://${var.bucket_name}/gold/receita_por_categoria/"
  }

  s3_target {
    path = "s3://${var.bucket_name}/gold/funil_por_categoria/"
  }
}
