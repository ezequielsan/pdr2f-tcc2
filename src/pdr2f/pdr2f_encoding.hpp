/*******************************************************************************
 * pdr2f_encoding.hpp: codificacao de uma rotulacao em vetor de chaves, usada
 * para inserir solucoes na populacao inicial (warm start).
 *
 * Para o decodificador por limiares a codificacao e' exata: a chave
 * (rotulo + r)/4, com r sorteado em [0,1), reproduz o rotulo. Para o
 * decodificador por permutacao ela e' aproximada: os vertices com rotulo >= 2
 * sao colocados no inicio da ordem de percurso, e o peso da solucao
 * decodificada pode diferir do peso da rotulacao original.
 ******************************************************************************/

#ifndef PDR2F_ENCODING_HPP_
#define PDR2F_ENCODING_HPP_

#include <random>
#include <vector>

/// Codifica uma rotulacao para o decodificador por limiares. Exata.
inline std::vector<double> encode_threshold(const std::vector<unsigned>& f,
                                            std::mt19937& rng)
{
    std::uniform_real_distribution<double> noise(0.0, 1.0);

    std::vector<double> keys(f.size());
    for(std::size_t v = 0; v < f.size(); ++v)
        keys[v] = (static_cast<double>(f[v]) + noise(rng)) / 4.0;

    return keys;
}

/// Codifica uma rotulacao para o decodificador por permutacao. Aproximada:
/// coloca os protetores (rotulo >= 2) na frente da ordem de percurso.
inline std::vector<double> encode_permutation(const std::vector<unsigned>& f,
                                              std::mt19937& rng)
{
    std::uniform_real_distribution<double> front(0.0, 0.5);
    std::uniform_real_distribution<double> back(0.5, 1.0);

    std::vector<double> keys(f.size());
    for(std::size_t v = 0; v < f.size(); ++v)
        keys[v] = (f[v] >= 2) ? front(rng) : back(rng);

    return keys;
}

#endif
