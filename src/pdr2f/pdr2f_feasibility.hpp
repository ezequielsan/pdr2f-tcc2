/*******************************************************************************
 * pdr2f_feasibility.hpp: verificacao de viabilidade de uma rotulacao
 * f: V -> {0,1,2,3} pela caracterizacao local do PDR2F, em O(n + m).
 *
 * Com PN(v) = { w em N(v) : f(w) >= 2 }, a rotulacao e' viavel se, e somente
 * se, para todo vertice v:
 *   Condicao 1: se f(v) = 0, entao PN(v) e' nao vazio;
 *   Condicao 2: se f(v) = 2, entao existe no maximo um vizinho w com f(w) = 0
 *               e PN(w) = {v}.
 ******************************************************************************/

#ifndef PDR2F_FEASIBILITY_HPP_
#define PDR2F_FEASIBILITY_HPP_

#include "pdr2f/pdr2f_instance.hpp"

#include <string>
#include <vector>

/// Resultado da verificacao: ou nao ha violacao, ou ha uma, com o vertice
/// onde ela foi detectada.
struct PDR2F_Violation {
    enum Kind {
        NONE,
        WRONG_SIZE,
        INVALID_LABEL,
        UNPROTECTED_ZERO,
        OVERLOADED_TWO
    };

    Kind kind;
    unsigned vertex;
};

/// Verifica a rotulacao em O(n + m) e devolve a primeira violacao encontrada.
PDR2F_Violation check_feasibility(const PDR2F_Instance& instance,
                                  const std::vector<unsigned>& f);

/// Atalho para quando so' interessa viavel ou nao.
inline bool is_feasible(const PDR2F_Instance& instance,
                        const std::vector<unsigned>& f) {
    return check_feasibility(instance, f).kind == PDR2F_Violation::NONE;
}

/// Peso da rotulacao, omega(f) = soma dos rotulos. E' a funcao objetivo.
unsigned weight(const std::vector<unsigned>& f);

/// Mensagem legivel para relatorios e mensagens de erro.
std::string violation_text(const PDR2F_Violation& violation);

#endif
