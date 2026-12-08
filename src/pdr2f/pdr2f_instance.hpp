/*******************************************************************************
 * pdr2f_instance.hpp: instancia do Problema da Dominacao Romana 2-Forte.
 *
 * O grafo e' lido de um arquivo com a matriz de adjacencia, uma linha por
 * vertice, com as mesmas regras de leitura do modelo de PLI (pli.jl):
 *   - o numero de vertices e' o numero de linhas nao vazias;
 *   - qualquer valor diferente de zero representa uma aresta;
 *   - a diagonal e' ignorada;
 *   - uma linha com numero de valores diferente de n e' erro;
 *   - vertices isolados sao preservados.
 * Separadores aceitos: espaco, tabulacao e virgula.
 ******************************************************************************/

#ifndef PDR2F_INSTANCE_HPP_
#define PDR2F_INSTANCE_HPP_

#include <string>
#include <vector>

class PDR2F_Instance {
public:
    /// Le a matriz de adjacencia do arquivo. Lanca std::runtime_error se o
    /// arquivo nao abrir, estiver vazio ou nao for quadrado.
    explicit PDR2F_Instance(const std::string& filename);

    /// Numero de vertices, rotulados de 0 a num_nodes - 1.
    unsigned num_nodes;

    /// Numero de arestas (nao orientadas, sem a diagonal).
    unsigned num_edges;

    /// Listas de adjacencia, ordenadas em ordem crescente.
    std::vector<std::vector<unsigned>> adj;

    /// Vizinhos de v.
    const std::vector<unsigned>& neighbors(unsigned v) const { return adj[v]; }

    /// Grau de v. Um vertice isolado tem grau 0 e, no PDR2F, recebe
    /// obrigatoriamente rotulo 1.
    unsigned degree(unsigned v) const {
        return static_cast<unsigned>(adj[v].size());
    }
};

#endif
