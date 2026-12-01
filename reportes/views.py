from django.http import HttpResponse
from django.shortcuts import render

from comun import tiempo
from comun.vistas import solo_admin
from inventario import servicios as inventario

from . import excel, servicios

VISTAS = [("resumen", "Resumen"), ("graficos", "Gráficos"), ("ranking", "Ranking"), ("meses", "Comparar meses"), ("medicos", "Médicos"),
          ("inventario", "Inventario"), ("turnos", "Cierres de caja"), ("auditoria", "Auditoría")]


@solo_admin
def reportes(request):
    mes_texto = request.GET.get("mes") or tiempo.mes_actual()  # mes de Bolivia, no UTC (H-08)
    anio, mes = tiempo.leer_mes(mes_texto)
    vista = request.GET.get("vista", "resumen")
    contexto = {"vista": vista, "vistas": VISTAS, "mes": f"{anio}-{mes:02d}", "resumen": servicios.resumen_mes(anio, mes)}
    inicio, fin = tiempo.rango_del_mes(anio, mes)
    if vista == "resumen":
        contexto["dias"] = servicios.por_dia(anio, mes)
        dia = request.GET.get("dia")
        if dia:
            from datetime import date
            try:
                fecha = date.fromisoformat(dia)
                from ventas.servicios import ventas_del_dia
                contexto["dia"] = fecha
                contexto["ventas_dia"] = ventas_del_dia(fecha).select_related("usuario").prefetch_related("lineas").order_by("-momento")
            except ValueError:
                pass
    elif vista == "graficos":
        horas, semana = servicios.por_hora_y_semana(anio, mes)
        dias = list(reversed(servicios.por_dia(anio, mes)))
        contexto.update({"horas": horas, "semana": semana, "dias_graf": dias,
                         "max_horas": servicios.escala(h["ventas"] for h in horas), "max_semana": servicios.escala(s["ventas"] for s in semana),
                         "max_dias": servicios.escala(d["bruto"] for d in dias)})
    elif vista == "ranking":
        contexto["ranking"] = servicios.ranking(inicio, fin)
        contexto["orden"] = request.GET.get("orden", "por_ingreso")
    elif vista == "meses":
        meses = servicios.comparar_meses()
        contexto.update({"meses": meses, "max_meses": servicios.escala(m["bruto"] for m in meses)})
    elif vista == "medicos":
        contexto["medicos"] = servicios.medicos(inicio, fin)
    elif vista == "inventario":
        contexto.update({"valor": inventario.valor_del_inventario(), "sin_movimiento": servicios.sin_movimiento()})
    elif vista == "turnos":
        contexto["turnos"] = servicios.turnos()
    elif vista == "auditoria":
        contexto["q"] = request.GET.get("q", "")
        contexto["registros"] = servicios.auditoria(contexto["q"])
    return render(request, "reportes/reportes.html", contexto)


@solo_admin
def exportar(request):
    anio, mes = tiempo.leer_mes(request.GET.get("mes"))
    detallado = request.GET.get("tipo") == "detallado"
    respuesta = HttpResponse(excel.reporte_mes(anio, mes, detallado), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    respuesta["Content-Disposition"] = f'attachment; filename="Reporte_Farmacia_{"Detallado" if detallado else "Simple"}_{anio}-{mes:02d}.xlsx"'
    return respuesta
