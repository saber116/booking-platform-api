from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler


class SlotAlreadyBookedError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = 'This slot is no longer available.'
    default_code = 'slot_already_booked'


class BookingStateError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = 'This booking is in an invalid state for the requested action.'
    default_code = 'booking_state_error'


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        response.data = {
            'error': {
                'code': getattr(exc, 'default_code', 'error'),
                'detail': response.data,
            }
        }
    return response
