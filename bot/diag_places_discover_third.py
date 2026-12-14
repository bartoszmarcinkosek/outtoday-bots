"""diag_places_discover, trzecia lista kategorii, wszystkie emiraty (tylko odczyt). diag.yml script=diag_places_discover_third."""
import os, runpy
os.environ["PD_EXTRA"] = "2"
os.environ["PD_CITIES"] = "Dubai,Abu Dhabi,Sharjah,Ajman,Ras Al Khaimah,Fujairah,Al Ain,Umm Al Quwain"
runpy.run_path(os.path.join(os.path.dirname(__file__), "diag_places_discover.py"), run_name="__main__")
