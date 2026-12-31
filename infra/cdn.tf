# Key pair for signed URLs: CloudFront holds the public key, the API keeps the
# private key encrypted in SSM Parameter Store.
# Note: the private key is also stored in Terraform state, so keep state private.
resource "tls_private_key" "signing" {
  algorithm = "RSA"
  rsa_bits  = 2048
}

resource "aws_cloudfront_public_key" "signing" {
  name        = "${var.project}-signing-key"
  encoded_key = tls_private_key.signing.public_key_pem
}

resource "aws_cloudfront_key_group" "signing" {
  name  = "${var.project}-key-group"
  items = [aws_cloudfront_public_key.signing.id]
}

resource "aws_ssm_parameter" "signing_key" {
  name  = "/${var.project}/cloudfront-signing-key"
  type  = "SecureString"
  value = tls_private_key.signing.private_key_pem
}

resource "aws_cloudfront_origin_access_control" "media" {
  name                              = "${var.project}-oac"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

data "aws_cloudfront_cache_policy" "optimized" {
  name = "Managed-CachingOptimized"
}

resource "aws_cloudfront_distribution" "cdn" {
  enabled     = true
  comment     = "${var.project} private media"
  price_class = "PriceClass_100" # Europe and North America edge locations only - cheapest

  origin {
    domain_name              = aws_s3_bucket.media.bucket_regional_domain_name
    origin_id                = "media-s3"
    origin_access_control_id = aws_cloudfront_origin_access_control.media.id
  }

  default_cache_behavior {
    target_origin_id       = "media-s3"
    viewer_protocol_policy = "redirect-to-https"
    allowed_methods        = ["GET", "HEAD"]
    cached_methods         = ["GET", "HEAD"]
    cache_policy_id        = data.aws_cloudfront_cache_policy.optimized.id
    trusted_key_groups     = [aws_cloudfront_key_group.signing.id] # every request needs a valid signature
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    cloudfront_default_certificate = true
  }
}
