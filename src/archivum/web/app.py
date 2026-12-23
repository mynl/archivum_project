from pathlib import Path

from flask import Flask
from ..cli import LibraryContext

# The single source for front-end library versions: base.html builds its CDN
# URLs from this, and About reports it, so the two cannot disagree.
FRONTEND_VERSIONS = {
    "bootstrap": "5.3.3",
    "bootstrap-icons": "1.11.3",
    "htmx": "1.9.10",
}

# The vendored PDF.js viewer records its own version beside the files.
_PDFJS_VERSION = Path(__file__).parent / "static" / "vendor" / "pdfjs" / "VERSION"
if _PDFJS_VERSION.exists():
    FRONTEND_VERSIONS["pdf.js"] = _PDFJS_VERSION.read_text(encoding="utf-8").strip()


def create_app():
    app = Flask(__name__)
    try:
        from ..analytics.semantic import warm_semantic_projection, warm_transformer_model

        warm_semantic_projection(background=True)
        warm_transformer_model(background=True)
    except Exception:
        app.logger.warning("Could not start semantic warmup.", exc_info=True)
    
    # Import routes after app is created to avoid circular imports
    from . import routes
    app.register_blueprint(routes.bp)
    
    @app.before_request
    def set_admin_status():
        from flask import request, g
        # We strictly check the IMMEDIATE caller. 
        # If it's the VPS bridge (10.8.0.1), it's a guest.
        # If it's 10.8.0.2 (VPN) or local, it's Admin.
        remote_ip = request.remote_addr
        g.is_admin = remote_ip != '10.8.0.1'

    @app.context_processor
    def inject_lib():
        from flask import g
        from .. import watch
        return dict(
            lib=LibraryContext.get(),
            # an in-memory list, empty unless `serve` started a folder watch
            watched_pending=watch.pending(),
            is_admin=getattr(g, 'is_admin', False),
            frontend_versions=FRONTEND_VERSIONS,
        )
        
    return app
