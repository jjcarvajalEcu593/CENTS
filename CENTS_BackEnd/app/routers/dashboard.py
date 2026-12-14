"""Blueprint del dashboard principal."""

from flask import Blueprint, jsonify

from app.core.dependencias import obtener_usuario_actual_id
from app.services import dashboard_service

bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@bp.get("")
def obtener_dashboard():
    user_id = obtener_usuario_actual_id()
    return jsonify(dashboard_service.obtener_dashboard(user_id)), 200
