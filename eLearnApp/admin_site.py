from django.contrib.admin import AdminSite

class ElearnAdminSite(AdminSite):
    site_header = "eLearn Administration"
    site_title = "eLearn Admin"
    index_title = "Dashboard"

    def each_context(self, request):
        text = super().each_context(request)
        text["role_setup_note"] = (
            "For Amin accounts to access API and HTML pages, setup Profile and Teacher or Student to gain their respective permissions. "
            "Without a Profile and role, no views and API endpoints can be accessed."
        )
        return text