"""Blueprint de consejos financieros diarios y aleatorios."""

from flask import Blueprint, jsonify, request

from app.services import dashboard_service

bp = Blueprint("consejos", __name__, url_prefix="/consejos")


@bp.get("")
def obtener_consejos():
    aleatorio = request.args.get("aleatorio", "false").strip().lower() in {"1", "true", "si", "yes"}
    return jsonify(dashboard_service.obtener_consejos(aleatorio=aleatorio)), 200
