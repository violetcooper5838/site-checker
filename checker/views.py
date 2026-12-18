import idna
from django.shortcuts import render
from django.views.decorators.http import require_http_methods

from .addresses import lookup_addresses
from .forms import DomainForm
from .geo import describe_addresses
from .registration import lookup_registration


@require_http_methods(["GET", "POST"])
def home(request):
    form = DomainForm(request.POST if request.method == "POST" else None)
    context = {"form": form}
    if form.is_valid():
        host = form.cleaned_data["address"]
        context.update(host=host, display_host=idna.decode(host))
        context["records"] = describe_addresses(lookup_addresses(host))
        context["registration"] = lookup_registration(host)
        # Avoid echoing a URL's query string or fragment in the result.
        context["form"] = DomainForm(initial={"address": host})
    return render(request, "checker/home.html", context)
