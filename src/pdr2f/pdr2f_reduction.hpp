/*******************************************************************************
 * pdr2f_reduction.hpp: busca local de reducao de pesos.
 *
 * Percorre os vertices em ordem fixa (0, 1, ..., n-1), em uma unica passagem,
 * e tenta diminuir o rotulo de cada vertice uma unidade por vez, aceitando a
 * reducao apenas quando a solucao continua viavel. Para nao repetir a
 * verificacao global a cada tentativa, mantem a contagem de protetores de cada
 * vertice e verifica somente as condicoes que a reducao pode violar:
 *   3 -> 2: Condicao 2 em v;
 *   2 -> 1: Condicao 1 nos vizinhos de rotulo 0 e Condicao 2 nos protetores
 *           que passam a ser exclusivos de algum deles;
 *   1 -> 0: Condicao 1 em v e, se v tiver um unico protetor, Condicao 2 nele.
 *
 * O vetor de chaves nao e' alterado.
 ******************************************************************************/

#ifndef PDR2F_REDUCTION_HPP_
#define PDR2F_REDUCTION_HPP_

#include "pdr2f/pdr2f_instance.hpp"

#include <vector>

/// Executa uma passagem de reducao sobre f, em ordem fixa, mantendo a
/// viabilidade. Pressupoe que f JA' E' VIAVEL na entrada; o comportamento com
/// entrada inviavel nao e' definido.
///
/// Devolve quantas reducoes de uma unidade foram aceitas, isto e', quanto o
/// peso diminuiu.
unsigned reduce_pass(const PDR2F_Instance& instance, std::vector<unsigned>& f);

/// Versao de REFERENCIA, lenta: tenta cada reducao e usa a verificacao global
/// O(n+m) para decidir. Existe para validar a versao rapida nos testes.
unsigned reduce_pass_reference(const PDR2F_Instance& instance,
                               std::vector<unsigned>& f);

#endif
