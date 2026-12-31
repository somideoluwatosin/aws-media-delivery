output "api_url" {
  value = aws_apigatewayv2_api.http.api_endpoint
}

output "cdn_domain" {
  value = aws_cloudfront_distribution.cdn.domain_name
}

output "bucket" {
  value = aws_s3_bucket.media.id
}

output "user_pool_id" {
  value = aws_cognito_user_pool.users.id
}

output "user_pool_client_id" {
  value = aws_cognito_user_pool_client.web.id
}
