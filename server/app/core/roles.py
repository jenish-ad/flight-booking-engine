"""Permission codenames and the built-in groups that hold them.

Routes check these codenames. `manage.py` creates the permissions and the
Admins group in the database the first time an admin is made, and re-links
them on every later run, so adding a codename here reaches existing admins
the next time `create-admin` or `grant-admin` runs.
"""


class Perm:
    VIEW_DASHBOARD = "admin.view_dashboard"
    VIEW_USERS = "users.view_user"
    CHANGE_USERS = "users.change_user"
    VIEW_ORDERS = "orders.view_order"
    CHANGE_ORDERS = "orders.change_order"
    VIEW_PAYMENTS = "payments.view_payment"


PERMISSION_DESCRIPTIONS = {
    Perm.VIEW_DASHBOARD: "Open the admin dashboard",
    Perm.VIEW_USERS: "See every user's account",
    Perm.CHANGE_USERS: "Change other users' accounts and roles",
    Perm.VIEW_ORDERS: "See every user's orders",
    Perm.CHANGE_ORDERS: "Change or cancel any user's order",
    Perm.VIEW_PAYMENTS: "See every payment",
}

# "Admin" in the UI means holding VIEW_DASHBOARD, from any group or directly.
ADMIN_PERMISSION = Perm.VIEW_DASHBOARD

ADMIN_GROUP = "Admins"
ADMIN_GROUP_DESCRIPTION = "Staff who run the site: every permission above"
ADMIN_PERMISSIONS = list(PERMISSION_DESCRIPTIONS)
