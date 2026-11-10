"""Capa: evaluación. Comprueba que el catálogo ficticio es coherente y cubre los casos previstos."""

from datos_ficticios import catalogo
from comun.modelo import EstadoEntrada


def _articulos_por_ref():
    return {a.ref_interna: a for a in catalogo.articulos()}


def _entrada(numero):
    return next(e for e in catalogo.entradas() if e.numero == numero)


def _pedido(numero):
    return next(p for p in catalogo.pedidos() if p.numero == numero)


def _caso(numero_caso):
    return _entrada(next(n for n, c in catalogo.CASOS_ENTRADA.items() if c.caso == numero_caso))


def _stock_total(stock, ref):
    return sum(s.cantidad for s in stock if s.ref_interna == ref)


def test_hay_entre_30_y_40_variantes_de_8_modelos():
    assert len(catalogo.MODELOS) == 8
    assert 30 <= len(catalogo.articulos()) <= 40


def test_las_referencias_y_los_ean_no_se_repiten():
    articulos = catalogo.articulos()
    assert len({a.ref_interna for a in articulos}) == len(articulos)
    assert len({a.ref_proveedor for a in articulos}) == len(articulos)
    assert len({a.ean for a in articulos}) == len(articulos)


def test_los_ean_son_validos_y_de_rango_interno():
    for articulo in catalogo.articulos():
        digitos = [int(d) for d in articulo.ean]
        assert len(digitos) == 13
        assert articulo.ean.startswith("200")
        assert (sum(digitos[0::2]) + 3 * sum(digitos[1::2])) % 10 == 0


def test_los_nombres_se_ven_ficticios():
    assert all("Demo" in p.nombre for p in catalogo.proveedores())
    assert all("Demo" in a.descripcion for a in catalogo.articulos())


def test_cada_articulo_lleva_el_modelo_de_su_referencia():
    assert all(a.ref_interna.startswith(f"{a.modelo}-") for a in catalogo.articulos())
    assert len({a.modelo for a in catalogo.articulos()}) == len(catalogo.MODELOS)


def test_cada_ubicacion_pertenece_a_un_almacen_del_catalogo():
    ubicaciones = catalogo.ubicaciones()
    assert {u.codigo for u in ubicaciones} == set(catalogo.UBICACIONES)
    assert {u.almacen for u in ubicaciones} == {catalogo.ALMACEN_CENTRAL, catalogo.ALMACEN_TIENDA}


def test_cada_articulo_tiene_un_proveedor_conocido():
    codigos = {p.codigo for p in catalogo.proveedores()}
    assert all(a.proveedor in codigos for a in catalogo.articulos())


def test_hay_entre_5_y_8_pedidos_con_articulos_de_su_proveedor():
    articulos = _articulos_por_ref()
    pedidos = catalogo.pedidos()
    assert 5 <= len(pedidos) <= 8
    for pedido in pedidos:
        assert pedido.lineas
        assert all(articulos[l.ref_interna].proveedor == pedido.proveedor for l in pedido.lineas)


def test_los_pedidos_no_comparten_articulos():
    refs = [l.ref_interna for p in catalogo.pedidos() for l in p.lineas]
    assert len(refs) == len(set(refs))


def test_las_entradas_usan_articulos_y_ubicaciones_conocidos():
    articulos = _articulos_por_ref()
    for entrada in catalogo.entradas():
        for linea in entrada.lineas:
            assert linea.ref_interna in articulos
            assert linea.ubicacion in catalogo.UBICACIONES


def test_cada_caso_de_entrada_esta_cubierto_una_vez():
    casos = [c.caso for c in catalogo.CASOS_ENTRADA.values()]
    assert sorted(casos) == [0, 0, 11, 12, 13, 14, 15, 16]
    assert set(catalogo.CASOS_ENTRADA) == {e.numero for e in catalogo.entradas()}


def test_entradas_bien_hechas_coinciden_con_su_pedido():
    for numero, caso in catalogo.CASOS_ENTRADA.items():
        if caso.caso != 0:
            continue
        entrada = _entrada(numero)
        pedido = _pedido(entrada.pedido_base)
        assert {(l.ref_interna, l.cantidad) for l in entrada.lineas} == {
            (l.ref_interna, l.cantidad) for l in pedido.lineas
        }
    estados = {_entrada(n).estado for n, c in catalogo.CASOS_ENTRADA.items() if c.caso == 0}
    assert estados == {EstadoEntrada.BORRADOR, EstadoEntrada.CONTABILIZADA}


def test_caso_11_variante_equivocada_del_mismo_modelo_y_mismo_total():
    entrada = _caso(11)
    pedido = _pedido(entrada.pedido_base)
    pedida, recibida = pedido.lineas[0], entrada.lineas[0]
    articulos = _articulos_por_ref()
    assert pedida.ref_interna != recibida.ref_interna
    assert pedida.cantidad == recibida.cantidad
    assert articulos[pedida.ref_interna].descripcion == articulos[recibida.ref_interna].descripcion


def test_caso_12_una_linea_entra_en_otro_almacen():
    entrada = _caso(12)
    ubicaciones = {l.ubicacion for l in entrada.lineas}
    assert ubicaciones == {catalogo.UBICACION_RECEPCION, catalogo.UBICACION_TIENDA}


def test_caso_13_cantidad_tecleada_con_un_cero_de_mas():
    entrada = _caso(13)
    pedido = _pedido(entrada.pedido_base)
    assert entrada.lineas[0].cantidad == pedido.lineas[0].cantidad * 10


def test_caso_14_entrada_sin_pedido_base():
    entrada = _caso(14)
    refs_en_pedidos = {l.ref_interna for p in catalogo.pedidos() for l in p.lineas}
    assert entrada.pedido_base is None
    assert not {l.ref_interna for l in entrada.lineas} & refs_en_pedidos


def test_caso_15_entrega_parcial_contabilizada():
    entrada = _caso(15)
    pedido = _pedido(entrada.pedido_base)
    assert entrada.estado == EstadoEntrada.CONTABILIZADA
    assert 0 < entrada.lineas[0].cantidad < pedido.lineas[0].cantidad


def test_caso_16_stock_previo_negativo():
    entrada = _caso(16)
    assert _stock_total(catalogo.stock_inicial(), entrada.lineas[0].ref_interna) < 0


def test_hay_un_pedido_sin_entrada_para_la_recepcion_a_mano():
    con_entrada = {e.pedido_base for e in catalogo.entradas()}
    assert catalogo.PEDIDO_RECEPCION_MANUAL not in con_entrada
    assert _pedido(catalogo.PEDIDO_RECEPCION_MANUAL)


def test_el_stock_inicial_no_repite_articulo_y_ubicacion():
    claves = [(s.ref_interna, s.ubicacion) for s in catalogo.stock_inicial()]
    assert len(claves) == len(set(claves))


def test_el_stock_final_suma_solo_las_entradas_contabilizadas():
    inicial, final = catalogo.stock_inicial(), catalogo.stock_final()
    for entrada in catalogo.entradas():
        for linea in entrada.lineas:
            diferencia = _stock_total(final, linea.ref_interna) - _stock_total(inicial, linea.ref_interna)
            esperado = linea.cantidad if entrada.estado == EstadoEntrada.CONTABILIZADA else 0
            assert diferencia == esperado


def test_el_catalogo_es_determinista():
    assert catalogo.articulos() == catalogo.articulos()
    assert catalogo.stock_final() == catalogo.stock_final()
