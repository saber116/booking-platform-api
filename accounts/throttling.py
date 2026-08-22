from rest_framework.throttling import AnonRateThrottle


class RegisterThrottle(AnonRateThrottle):
    scope = 'register'


class VerifyEmailThrottle(AnonRateThrottle):
    scope = 'verify_email'


class ResendVerificationThrottle(AnonRateThrottle):
    scope = 'resend_verification'
