"""Pruebas del seguimiento con datos de juguete. Ejecutar: python3 -I seguimiento/test_seguimiento.py"""
import os, sys, unittest, tempfile, filecmp
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.path.insert(0, os.path.dirname(AQUI))
import pandas as pd, numpy as np
import nucleo as N

def F(u, k, fecha, pred, base=3.0, ver='v1', h='h1', foto=None):
    return {'usuario': u, 'clave': k, 'tmdb': k, 'slug': 's' + k, 'fecha_pred': fecha, 'foto': foto or N.dia_local(fecha) + '-semanal',
            'version': ver, 'hash_modelo': h, 'n_entreno': 100, 'pred': pred, 'pred_base': base, 'media_lb': 3.5,
            'n_notas_lb': 1000, 'origen': 'candidata'}
C = lambda rows: pd.DataFrame(rows, columns=N.FOTO_COLS)
H0 = pd.DataFrame(columns=N.HIST_COLS)
META = {str(k): ('Peli %s' % k, 2020, 's%s' % k, str(k)) for k in range(100)}
CTX = dict(inicio_sistema='2026-11-01', inicio_ventana='2026-11-01', hay_caducadas=False)

def ev(cands, notas, cono=None, hist=H0, hoy='2026-12-20', vistas=None, ctx=CTX):
    vistas = vistas if vistas is not None else {u: set(n) for u, n in notas.items()}
    cono = cono if cono is not None else {u: [] for u in notas}
    return N.evaluar(cands, hist, notas, vistas, cono, hoy, META, **ctx)

class Clasificacion(unittest.TestCase):
    def test_primera_ejecucion_no_evalua(self):
        h, c, r, res = N.evaluar(C([]), H0, {'a': {'1': (4.0, '', False)}}, {'a': {'1'}}, None, '2026-12-20', META, **CTX)
        self.assertEqual(len(h), 0); self.assertEqual(c, {'a': ['1']}); self.assertTrue(res['primera_ejecucion'])

    def test_estricta(self):
        h, *_ = ev(C([F('a', '1', '2026-12-13T06:13', 3.5)]), {'a': {'1': (4.0, '2026-12-15', False)}})
        x = h.iloc[0]
        self.assertEqual((x.conjunto, x.motivo, x.dias_pred_a_vista), ('estricta', '', 2)); self.assertAlmostEqual(x.err, -0.5)

    def test_mismo_dia_sin_anterior_es_ampliada(self):
        h, _, ret, _ = ev(C([F('a', '1', '2026-12-13T06:13', 3.5)]), {'a': {'1': (4.0, '2026-12-13', False)}})
        self.assertEqual((h.iloc[0].conjunto, h.iloc[0].motivo), ('ampliada', 'mismo_dia'))
        self.assertEqual(ret[0][:2], ('a', '1'))  # se retiene para poder reclasificar

    def test_mismo_dia_con_anterior_usa_la_anterior(self):
        h, *_ = ev(C([F('a', '1', '2026-12-06T06:13', 3.1), F('a', '1', '2026-12-13T06:13', 3.9)]), {'a': {'1': (4.0, '2026-12-13', False)}})
        self.assertEqual((h.iloc[0].conjunto, h.iloc[0].fecha_pred), ('estricta', '2026-12-06T06:13'))

    def test_hora_madrid_frente_a_utc(self):
        cands = C([F('a', '1', '2026-12-12T23:30', 3.5)])  # en Madrid ya es el 13 a las 0:30
        h, *_ = ev(cands, {'a': {'1': (4.0, '2026-12-13', False)}})
        self.assertEqual(h.iloc[0].motivo, 'mismo_dia')
        h, *_ = ev(cands, {'a': {'1': (4.0, '2026-12-14', False)}})
        self.assertEqual(h.iloc[0].conjunto, 'estricta')
        self.assertEqual(N.dia_local('2026-07-01T22:30'), '2026-07-02')  # verano: UTC+2

    def test_sin_fecha_es_ampliada(self):
        h, _, ret, _ = ev(C([F('a', '1', '2026-12-13T06:13', 3.5)]), {'a': {'1': (4.0, '', False)}})
        self.assertEqual((h.iloc[0].conjunto, h.iloc[0].motivo, h.iloc[0].fecha_vista_fiable), ('ampliada', 'fecha_vista_desconocida', 'no'))
        self.assertEqual([x[3] for x in ret], ['ampliada'])

    def test_sin_prediccion(self):
        h, *_ = ev(C([]), {'a': {'1': (4.0, '2026-12-15', False)}})
        self.assertEqual((h.iloc[0].conjunto, h.iloc[0].motivo), ('excluida', 'sin_prediccion')); self.assertTrue(pd.isna(h.iloc[0].pred))

    def test_visionado_anterior_a_todas_las_predicciones(self):
        cands = C([F('a', '1', '2026-12-06T06:13', 3.1), F('a', '1', '2026-12-13T06:13', 3.9)])
        h, *_ = ev(cands, {'a': {'1': (4.0, '2026-12-03', False)}})  # visionado anterior a todas: excluida
        self.assertEqual((h.iloc[0].conjunto, h.iloc[0].motivo), ('excluida', 'prediccion_posterior_al_visionado'))
        ctx = dict(inicio_sistema='2026-11-01', inicio_ventana='2026-12-06', hay_caducadas=True)
        h, *_ = ev(cands, {'a': {'1': (4.0, '2026-12-03', False)}}, ctx=ctx)  # la peli ya estaba al principio de la ventana
        self.assertEqual(h.iloc[0].motivo, 'prediccion_previa_caducada')
        ctx = dict(inicio_sistema='2026-12-06', inicio_ventana='2026-12-06', hay_caducadas=False)
        h, *_ = ev(cands, {'a': {'1': (4.0, '2026-12-03', False)}}, ctx=ctx)
        self.assertEqual(h.iloc[0].motivo, 'visionado_anterior_al_sistema')

class Reclasificacion(unittest.TestCase):
    def setUp(self):
        self.cands = C([F('a', '1', '2026-12-06T06:13', 3.1, 3.0, 'v1', 'h1'), F('a', '1', '2026-12-13T06:13', 3.9, 3.6, 'v2', 'h2')])
        self.h, self.cono, self.ret, _ = ev(self.cands, {'a': {'1': (4.0, '', False)}})
        self.assertEqual(self.h.iloc[0].fecha_pred, '2026-12-13T06:13')  # sin fecha: la más reciente

    def test_fecha_tardia_pasa_a_estricta_con_todos_los_campos(self):
        h, _, _, res = ev(self.cands, {'a': {'1': (4.0, '2026-12-10', False)}}, self.cono, self.h, '2026-12-27')
        x = h.iloc[0]
        self.assertEqual((x.conjunto, x.fecha_pred, x.version, x.hash_modelo, x.reclasificada, x.conjunto_anterior, x.fecha_pred_anterior),
                         ('estricta', '2026-12-06T06:13', 'v1', 'h1', '2026-12-27', 'ampliada', '2026-12-13T06:13'))
        self.assertAlmostEqual(x.pred, 3.1); self.assertAlmostEqual(x.pred_base, 3.0); self.assertAlmostEqual(x.err, -0.9)
        self.assertAlmostEqual(x.err_base, -1.0); self.assertEqual(x.dias_pred_a_vista, 4); self.assertEqual(res['a']['reclasificadas'], 1)
        h2, _, _, res2 = ev(self.cands, {'a': {'1': (4.0, '2026-12-10', False)}}, self.cono, h, '2027-01-03')  # idempotente
        self.assertEqual(res2['a']['reclasificadas'], 0); pd.testing.assert_frame_equal(h, h2)

    def test_fecha_tardia_anterior_a_todo_pasa_a_excluida(self):
        h, *_ = ev(self.cands, {'a': {'1': (4.0, '2026-12-02', False)}}, self.cono, self.h, '2026-12-27')
        self.assertEqual((h.iloc[0].conjunto, h.iloc[0].motivo), ('excluida', 'prediccion_posterior_al_visionado'))

    def test_fecha_tardia_sin_predicciones_conservadas_usa_la_propia(self):
        h, *_ = ev(C([]), {'a': {'1': (4.0, '2026-12-15', False)}}, self.cono, self.h, '2027-03-20')
        self.assertEqual((h.iloc[0].conjunto, h.iloc[0].fecha_pred), ('estricta', '2026-12-13T06:13'))

    def test_revisionado_descubierto_despues(self):
        h, *_ = ev(self.cands, {'a': {'1': (4.0, '', True)}}, self.cono, self.h, '2026-12-27')
        x = h.iloc[0]
        self.assertEqual((x.conjunto, x.motivo, x.revisionado), ('excluida', 'revisionado', 'si'))
        m = N.metricas(h, '2026-12-27')['usuarios']['a']
        self.assertEqual((m['principal']['total']['n'], m['referencia']['total']['n']), (0, 0))

class Revisionados(unittest.TestCase):
    def test_revisionado_conocido_no_entra(self):
        h, *_ = ev(C([F('a', '1', '2026-12-13T06:13', 3.5)]), {'a': {'1': (4.0, '', True)}})
        self.assertEqual((h.iloc[0].conjunto, h.iloc[0].revisionado), ('excluida', 'si')); self.assertAlmostEqual(h.iloc[0].pred, 3.5)

class Retrasos(unittest.TestCase):
    def semanas(self, n, desde='2026-11-01'):
        return C([F('a', '1', (pd.Timestamp(desde) + pd.Timedelta(weeks=i)).strftime('%Y-%m-%dT06:13'), 3.0 + i / 100) for i in range(n)])

    def test_retraso_de_tres_semanas(self):
        c = self.semanas(7)  # 1/11 ... 13/12
        h, *_ = ev(c, {'a': {'1': (4.0, '2026-11-25', False)}})  # vista el 25/11, detectada el 20/12
        self.assertEqual((h.iloc[0].conjunto, h.iloc[0].fecha_pred), ('estricta', '2026-11-22T06:13'))  # la más cercana anterior

    def test_varias_semanas_sin_sincronizar(self):
        c = self.semanas(8)  # la foto siguió prediciéndola tras verla (la sincronización fallaba)
        h, *_ = ev(c, {'a': {'1': (4.0, '2026-11-09', False)}}, hoy='2026-12-27')
        self.assertEqual((h.iloc[0].conjunto, h.iloc[0].fecha_pred), ('estricta', '2026-11-08T06:13'))

    def test_vista_sin_nota_se_retiene_y_se_evalua_despues(self):
        c = C([F('a', '1', '2026-12-06T06:13', 3.4)])
        h, cono, ret, res = ev(c, {'a': {}}, vistas={'a': {'1'}})
        self.assertEqual(res['a']['vistas_sin_nota_pendientes'], 1)
        r = N.actualizar_retenidas(pd.DataFrame(columns=N.RET_COLS), c, ret, h, '2026-12-20')
        self.assertEqual(len(r), 1)
        h, *_ = ev(r[N.FOTO_COLS], {'a': {'1': (5.0, '2026-12-08', False)}}, cono, h, '2027-02-21')  # fotos ya borradas
        self.assertEqual((h.iloc[0].conjunto, h.iloc[0].fecha_pred), ('estricta', '2026-12-06T06:13'))

    def test_retenidas_caducan_y_se_liberan(self):
        c = C([F('a', '1', '2026-12-06T06:13', 3.4)])
        r = N.actualizar_retenidas(pd.DataFrame(columns=N.RET_COLS), c, [('a', '1', '2027-03-14', 'ampliada')], H0, '2026-12-20')
        h = pd.DataFrame([{'usuario': 'a', 'clave': '1', 'conjunto': 'ampliada'}], columns=N.HIST_COLS)
        self.assertEqual(len(N.actualizar_retenidas(r, c, [], h, '2027-03-14')), 1)
        self.assertEqual(len(N.actualizar_retenidas(r, c, [], h, '2027-03-15')), 0)   # caducada
        h.loc[0, 'conjunto'] = 'estricta'
        self.assertEqual(len(N.actualizar_retenidas(r, c, [], h, '2026-12-27')), 0)   # ya no puede cambiar

class Idempotencia(unittest.TestCase):
    def test_doble_ejecucion_y_estado_perdido(self):
        c = C([F('a', '1', '2026-12-13T06:13', 3.5)])
        n = {'a': {'1': (4.0, '2026-12-15', False)}}
        h, cono, _, _ = ev(c, n)
        h2, *_ = ev(c, n, cono, h); h3, *_ = ev(c, n, {'a': []}, h)
        self.assertEqual((len(h2), len(h3)), (1, 1))

    def test_cambio_de_nota(self):
        c = C([F('a', '1', '2026-12-13T06:13', 3.5)])
        h, cono, _, _ = ev(c, {'a': {'1': (4.0, '2026-12-15', False)}})
        h, *_ = ev(c, {'a': {'1': (3.0, '2026-12-15', False)}}, cono, h, '2026-12-27')
        x = h.iloc[0]
        self.assertEqual((x.nota_real, x.nota_actual, x.fecha_cambio_nota), (4.0, 3.0, '2026-12-27')); self.assertAlmostEqual(x.err, -0.5)

class Metricas(unittest.TestCase):
    def test_principal_solo_estricta_y_cobertura(self):
        c = C([F('a', str(i), '2026-12-13T06:13', 3.5) for i in range(1, 5)])
        n = {'a': {'1': (4.0, '2026-12-15', False), '2': (3.0, '2026-12-16', False), '3': (5.0, '', False), '4': (2.0, '', True), '5': (4.0, '', False)}}
        h, *_ = ev(c, n)
        m = N.metricas(h, '2026-12-20')['usuarios']['a']
        self.assertEqual(m['principal']['total']['n'], 2); self.assertEqual(m['referencia']['total']['n'], 3)
        self.assertEqual(m['principal']['total']['modelo']['mae'], 0.5)
        self.assertEqual(m['cobertura']['estricta'], {'n': 2, 'pct': 0.4}); self.assertEqual(m['cobertura']['excluida']['n'], 2)
        self.assertEqual(m['cobertura']['motivos'], {'fecha_vista_desconocida': 1, 'revisionado': 1, 'sin_prediccion': 1})
        self.assertEqual(m['principal']['total']['comparacion']['conclusion'], 'no concluyente')
        self.assertIn('muestra pequeña', m['principal']['total']['aviso'])

class Integridad(unittest.TestCase):
    def test_referencias_completas_con_fotos_diarias_y_borradas(self):
        cat = [{'foto': f'2026-10-{d:02d}-diaria', 'fecha': f'2026-10-{d:02d}T07:47', 'version': 'v1', 'hash_modelo': 'h1', 'borrada': '2026-12-20'}
               for d in range(1, 31)]  # muchas fotos diarias ya borradas; el catálogo no se recorta
        cat.append({'foto': '2026-12-13-semanal', 'fecha': '2026-12-13T06:13', 'version': 'v2', 'hash_modelo': 'h2'})
        ret = C([F('a', '1', '2026-10-01T07:47', 3.0, foto='2026-10-01-diaria')]).assign(retener_hasta='2027-01-01', motivo_retencion='ampliada')
        fotos = C([F('a', '2', '2026-12-13T06:13', 3.0, ver='v2', h='h2')])
        self.assertEqual(N.integridad(fotos, ret, H0, cat), [])
        mal = fotos.copy(); mal.loc[0, 'version'] = np.nan
        self.assertTrue(any('sin version' in x for x in N.integridad(mal, ret, H0, cat)))
        self.assertTrue(any('no está en el catálogo' in x for x in N.integridad(fotos, ret, H0, cat[1:])))
        mal = fotos.copy(); mal.loc[0, 'hash_modelo'] = 'otro'
        self.assertTrue(any('distintos' in x for x in N.integridad(mal, ret, H0, cat)))

    def test_historial_conserva_metadatos(self):
        h, *_ = ev(C([F('a', '1', '2026-12-13T06:13', 3.5)]), {'a': {'1': (4.0, '2026-12-15', False)}})
        cat = [{'foto': '2026-12-13-semanal', 'fecha': '2026-12-13T06:13', 'version': 'v1', 'hash_modelo': 'h1'}]
        self.assertEqual(N.integridad(C([]), pd.DataFrame(columns=N.RET_COLS), h, cat), [])
        self.assertEqual((h.iloc[0].foto, h.iloc[0].n_entreno), ('2026-12-13-semanal', 100))

class Archivos(unittest.TestCase):
    def test_escritura_lectura_y_bytes_estables(self):
        d = tempfile.mkdtemp(); f1, f2 = os.path.join(d, 'a.csv.gz'), os.path.join(d, 'b.csv.gz')
        p = C([F('a', '0012', '2026-12-13T06:13', 3.456)])
        N.escribir(p, f1, N.FOTO_COLS); N.escribir(p, f2, N.FOTO_COLS)
        self.assertTrue(filecmp.cmp(f1, f2, shallow=False))
        q = N.leer(f1, N.FOTO_COLS); self.assertEqual(q.clave[0], '0012'); self.assertAlmostEqual(q.pred[0], 3.456)

    def test_migracion_formato_v1(self):
        old = pd.DataFrame([{**F('a', '1', '2026-12-17T08:44', 3.5), 'vista_sin_nota': ''}]).drop(columns='foto')
        m = N.migrar_pendientes(old)
        self.assertEqual(list(m.columns), N.FOTO_COLS); self.assertEqual(m.foto[0], '2026-12-17-semanal')

class Sync(unittest.TestCase):
    """sync.py: /films/ (sin fecha) y luego RSS (con fecha y revisionado) en la misma ejecución, y revisionados."""
    def test_fechas_y_revisionados(self):
        import model, sync
        d = tempfile.mkdtemp(); u = os.path.join(d, 'x'); os.makedirs(u)
        pd.DataFrame([{'Date': '2026-01-01', 'Name': 'Vieja', 'Year': 2000, 'Letterboxd URI': 'https://letterboxd.com/film/vieja/', 'Rating': 3.0}]).to_csv(os.path.join(u, 'ratings.csv'), index=False)
        pd.DataFrame([{'Date': '2026-01-01', 'Name': 'Vieja', 'Year': 2000, 'Letterboxd URI': 'https://letterboxd.com/film/vieja/'}]).to_csv(os.path.join(u, 'watched.csv'), index=False)
        pd.DataFrame(columns=['Date', 'Name', 'Year', 'Letterboxd URI']).to_csv(os.path.join(u, 'watchlist.csv'), index=False)
        g = lambda e: {'slug': e[0], 'name': e[0], 'year': '2026', 'rating': e[1], 'date': e[2], **({'rewatch': e[3]} if len(e) > 3 else {})}
        model.USERS, old = d, (sync.grid, sync.rss, sync.scrape.ensure)
        sync.grid = lambda user, kind: [g(('nueva', 4.0, ''))] if kind == 'films' else []
        sync.rss = lambda user: [g(('nueva', 4.0, '2026-12-14', 'No')), g(('vieja', 3.0, '2026-12-15', 'Yes'))]
        try:
            sync.sync('x', {'https://letterboxd.com/film/vieja/': {'slug': 'vieja'}})
        finally:
            sync.grid, sync.rss, sync.scrape.ensure = old
        R = pd.read_csv(os.path.join(u, 'ratings.csv'), dtype=str, keep_default_na=False).set_index('Name')
        self.assertEqual(len(R), 2)
        self.assertEqual((R.at['nueva', 'Date'], R.at['nueva', 'Rewatch']), ('2026-12-14', 'No'))
        self.assertEqual((R.at['Vieja', 'Date'], R.at['Vieja', 'Rewatch']), ('2026-01-01', 'Yes'))

class VersionesPorUsuario(unittest.TestCase):
    """Desde el 17-dic-2026: versión y hash por usuario en el catálogo, y columna sombras."""
    def test_sombras_ida_y_vuelta(self):
        d = {'v2-knn20': 3.41249, 'otra': 2.0}
        self.assertEqual(N.sombras_dict(N.sombras_txt(d)), {'v2-knn20': 3.412, 'otra': 2.0})
        self.assertEqual(N.sombras_dict(np.nan), {}); self.assertEqual(N.sombras_dict(''), {})

    def test_foto_antigua_sin_sombras_se_lee_igual(self):
        d = tempfile.mkdtemp(); p = os.path.join(d, 'f.csv.gz')
        vieja = [c for c in N.FOTO_COLS if c != 'sombras']
        x = pd.DataFrame([F('a', '1', '2026-12-13T06:13', 3.456)])[vieja]
        N.escribir(x, p, vieja)
        y = N.leer(p, N.FOTO_COLS)
        self.assertTrue(y.sombras.isna().all()); self.assertEqual(float(y.pred[0]), 3.456)

    def test_integridad_catalogo_mixto(self):
        f1 = F('a', '1', '2026-12-13T06:13', 3.5, ver='v1', h='h1')
        f2 = F('a', '2', '2026-12-18T06:13', 3.5, ver='v2', h='h2', foto='2026-12-18-despliegue')
        f3 = F('b', '2', '2026-12-18T06:13', 3.5, ver='v3', h='h3', foto='2026-12-18-despliegue')
        cat = [{'foto': '2026-12-13-semanal', 'version': 'v1', 'hash_modelo': 'h1'},
               {'foto': '2026-12-18-despliegue', 'version': {'a': 'v2', 'b': 'v3'}, 'hash_modelo': {'a': 'h2', 'b': 'h3'}}]
        self.assertEqual(N.integridad(C([f1, f2, f3]), C([]), H0, cat), [])
        malo = dict(f3, hash_modelo='hX')
        self.assertTrue(N.integridad(C([f1, f2, malo]), C([]), H0, cat))

    def test_sombras_llegan_al_historial_y_comparacion(self):
        filas = []
        for k in range(40):
            x = F('a', str(k), '2026-12-13T06:13', 3.0, base=3.5); x['sombras'] = 'v2-knn20=3.4'; filas.append(x)
        h, *_ = ev(C(filas), {'a': {str(k): (3.0, '2026-12-15', False) for k in range(40)}})
        self.assertTrue((h.sombras == 'v2-knn20=3.4').all())
        cm = N.metricas(h, '2026-12-20')['usuarios']['a']['comparacion_modelos']['principal']['v2-knn20']
        self.assertEqual((cm['n'], cm['mae_activo'], cm['mae_sombra'], cm['mae_base']), (40, 0.0, 0.4, 0.5))
        self.assertAlmostEqual(cm['frente_sombra']['mejora_mae'], 0.4); self.assertEqual(cm['aviso'], '')

    def test_sin_sombras_no_hay_comparacion(self):
        h, *_ = ev(C([F('a', '1', '2026-12-13T06:13', 3.5)]), {'a': {'1': (4.0, '2026-12-15', False)}})
        self.assertNotIn('comparacion_modelos', N.metricas(h, '2026-12-20')['usuarios']['a'])

    def test_conciertos_fuera_de_metricas_pero_en_historial(self):
        filas = []
        for k in range(40):
            x = F('a', str(k), '2026-12-13T06:13', 3.0, base=3.5); x['sombras'] = 'v2-knn20=3.4'; filas.append(x)
        h, *_ = ev(C(filas), {'a': {str(k): (3.0 if k >= 2 else 5.0, '2026-12-15', False) for k in range(40)}})
        u = N.metricas(h, '2026-12-20', conciertos={'0', '1'})['usuarios']['a']
        self.assertEqual(len(h), 40)  # el historial no pierde nada
        self.assertEqual((u['principal']['total']['n'], u['referencia']['total']['n']), (38, 38))
        self.assertEqual(u['principal']['total']['modelo']['mae'], 0.0)
        self.assertEqual(u['comparacion_modelos']['principal']['v2-knn20']['n'], 38)
        self.assertEqual(u['cobertura']['conciertos_excluidos'], {'estricta': 2, 'ampliada': 0, 'claves': ['0', '1']})
        self.assertEqual(u['cobertura']['notas_nuevas'], 40)
        sin = N.metricas(h, '2026-12-20')['usuarios']['a']
        self.assertEqual(sin['principal']['total']['n'], 40)

if __name__ == '__main__':
    unittest.main(verbosity=1)
