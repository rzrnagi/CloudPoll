from flask import Flask

app = Flask(__name__, template_folder="../templates", static_folder="../static")
app.jinja_env.globals["enumerate"] = enumerate

from app import routes  # noqa: E402, F401
