/*******************************************************************************
 * pdr2f_perm_decoder.hpp: decodificador por permutacao.
 *
 *   1. os vertices sao ordenados de forma crescente pela chave, com desempate
 *      pelo indice;
 *   2. cada vertice v ainda nao coberto, nessa ordem, recebe
 *      f(v) = min(3, |N[v] \ C|), e N[v] passa a ser coberto;
 *   3. opcionalmente, aplica-se a busca local de reducao.
 *
 * A solucao construida e' sempre viavel, sem necessidade de reparo. Como o
 * resultado depende apenas da ordem das chaves, o IPR usado com este
 * decodificador e' o baseado em permutacao, com a distancia de Kendall tau.
 ******************************************************************************/

#ifndef PDR2F_PERM_DECODER_HPP_
#define PDR2F_PERM_DECODER_HPP_

#include "heuristics/greedy_pdr2f.hpp"
#include "pdr2f/pdr2f_instance.hpp"

#include <vector>

/// Decodifica o vetor de chaves. Nao modifica as chaves.
/// Custo: O(n log n) para ordenar, mais O(n + m) para a varredura.
PDR2F_Solution decode_permutation(const PDR2F_Instance& instance,
                                  const std::vector<double>& keys,
                                  bool apply_reduction);

#endif
