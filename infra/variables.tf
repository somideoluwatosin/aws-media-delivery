variable "project" {
  description = "Name prefix for every resource"
  type        = string
  default     = "media-delivery"
}

variable "region" {
  description = "AWS region"
  type        = string
  default     = "eu-west-2"
}

variable "budget_email" {
  description = "Email that receives the monthly budget alerts"
  type        = string
}

variable "monthly_budget_usd" {
  description = "Monthly cost limit that triggers alerts"
  type        = number
  default     = 5
}

variable "allowed_origins" {
  description = "Web origins allowed to call the API and upload to S3"
  type        = list(string)
  default     = ["http://localhost:5173"]
}
