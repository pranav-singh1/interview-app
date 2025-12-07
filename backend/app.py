#!/usr/bin/env python3
"""Simple Flask API exposing an equation solver using SymPy."""

from __future__ import annotations

import os
from flask import Flask, jsonify, request
from sympy import Eq, solve
from sympy.parsing.sympy_parser import (
    parse_expr,
    standard_transformations,
    implicit_multiplication_application,
    convert_xor,
)


def create_app() -> Flask:
    app = Flask(__name__)

    @app.after_request
    def add_cors_headers(response):  # type: ignore[override]
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        return response

    @app.get("/solve")
    def solve_equation():
        equation = (request.args.get("equation") or "").strip()
        if not equation:
            return jsonify({"error": "Missing 'equation' query parameter"}), 400

        try:
            # Allow implicit multiplication (e.g. 2x instead of 2*x) and ^ for power
            transformations = (
                standard_transformations + (implicit_multiplication_application, convert_xor)
            )

            if "=" in equation:
                lhs_str, rhs_str = equation.split("=", 1)
            else:
                lhs_str, rhs_str = equation, "0"

            lhs = parse_expr(lhs_str, transformations=transformations)
            rhs = parse_expr(rhs_str, transformations=transformations)
            eq = Eq(lhs, rhs)

            free_symbols = list(eq.free_symbols)
            
            if not free_symbols:
                # Case where there are no variables, e.g. "1+1=2"
                if bool(eq):
                    return jsonify({"result": "True"})
                else:
                    return jsonify({"result": "False"})

            # Sort symbols to ensure deterministic choice if multiple exist, though usually there's one.
            # We'll solve for the first one alphabetically or just the first one found.
            free_symbols.sort(key=lambda s: s.name)
            variable = free_symbols[0]
            
            solutions = solve(eq, variable)
            
            # Format the solution nicely
            formatted_solutions = []
            for sol in solutions:
                formatted_solutions.append(str(sol))
            
            result_str = ", ".join(formatted_solutions)
            
            # If result is empty, it means no solution
            if not result_str and isinstance(solutions, list) and len(solutions) == 0:
                result_str = "No solution"

            return jsonify({"result": result_str})

        except Exception as e:
            return jsonify({"error": str(e)}), 400

    @app.route("/", methods=["GET"])
    def root():
        return jsonify({"message": "Equation API. Try /solve?equation=2*x+5=10"})

    return app


def run() -> None:
    port = int(os.environ.get("PORT", 8000))
    app = create_app()
    app.run(host="0.0.0.0", port=port, debug=False)


if __name__ == "__main__":
    run()
