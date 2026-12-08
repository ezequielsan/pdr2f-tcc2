/*******************************************************************************
 * greedy_pdr2f.hpp: heuristica gulosa de Djukanovic et al. (2025) para o
 * PDR2F, usada como solucao inicial do modelo de PLI e como referencia.
 *
 * Enquanto houver vertice nao coberto, escolhe o vertice v que cobre mais
 * vertices ainda nao cobertos, atribui a v uma unidade para si e uma para
 * cada vizinho que passa a cobrir, ate' o limite de 3, e marca N[v] como
 * coberto. Empates sao resolvidos ao acaso com o gerador recebido. A solucao
 * produzida e' sempre viavel.
 ******************************************************************************/

#ifndef GREEDY_PDR2F_HPP_
#define GREEDY_PDR2F_HPP_

#include "pdr2f/pdr2f_instance.hpp"

#include <random>
#include <vector>

struct PDR2F_Solution {
    unsigned weight;
    std::vector<unsigned> labels;
};

/// Executa o guloso. O gerador e' usado apenas no desempate.
PDR2F_Solution greedy_pdr2f(const PDR2F_Instance& instance, std::mt19937& rng);

#endif
