/*******************************************************************************
 * pdr2f_threshold_decoder.hpp: decodificador por limiares de Torres (2026),
 * com a busca local de reducao opcional.
 *
 *   1. cada chave define o rotulo do vertice: f(v) = min(floor(4 * chave), 3);
 *   2. o reparo de Torres (2026, Algoritmo 5) torna a rotulacao viavel:
 *        Regra 1: se f(v) = 0 e v nao tem protetor, v recebe 3 se o seu grau
 *                 for maior que 3 e 1 caso contrario;
 *        Regra 2: se f(v) = 2 e v e' protetor exclusivo de dois ou mais
 *                 vizinhos de rotulo 0, v recebe 3;
 *   3. opcionalmente, aplica-se a busca local de reducao.
 *
 * Com este decodificador, o IPR usado e' o direto, com a distancia de
 * pdr2f_distance.hpp.
 ******************************************************************************/

#ifndef PDR2F_THRESHOLD_DECODER_HPP_
#define PDR2F_THRESHOLD_DECODER_HPP_

#include "heuristics/greedy_pdr2f.hpp"
#include "pdr2f/pdr2f_instance.hpp"

#include <vector>

/// Rotulo de uma chave: quatro faixas de amplitude igual.
/// A chave 1.0 cairia na faixa 4, por isso o min.
inline unsigned threshold_label(double key) {
    const unsigned q = static_cast<unsigned>(key * 4.0);
    return q < 3u ? q : 3u;
}

/// Reparo de Torres (2026, Algoritmo 5). Deixa f viavel.
void repair_threshold(const PDR2F_Instance& instance, std::vector<unsigned>& f);

/// Decodifica o vetor de chaves: quartis, reparo e, opcionalmente, reducao.
/// Nao modifica as chaves.
PDR2F_Solution decode_threshold(const PDR2F_Instance& instance,
                                const std::vector<double>& keys,
                                bool apply_reduction);

#endif
