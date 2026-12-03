from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Custom user model of Videoflix.

    The email address is used as username. New users are inactive until
    they confirm their email via the activation link.
    """

