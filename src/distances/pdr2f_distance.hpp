/*******************************************************************************
 * pdr2f_distance.hpp: distancia entre cromossomos para o IPR com o
 * decodificador por limiares.
 *
 * A distancia e' o numero de vertices em que as rotulacoes induzidas pelos
 * dois cromossomos diferem, considerando os quatro rotulos. A funcao
 * affectSolution indica se a troca de um bloco de chaves pode alterar a
 * solucao, o que permite ao IPR evitar decodificacoes desnecessarias.
 *
 * Este cabecalho inclui a API BRKGA-MP-IPR e deve ser incluido por um unico
 * arquivo .cpp.
 ******************************************************************************/

#ifndef PDR2F_DISTANCE_HPP_
#define PDR2F_DISTANCE_HPP_

#include "decoders/pdr2f_threshold_decoder.hpp"

#include "compat/brkga_compat.hpp"
#include "brkga_mp_ipr.hpp"

#include <cstddef>

class PDR2F_ThresholdDistance: public BRKGA::DistanceFunctionBase {
public:
    PDR2F_ThresholdDistance() = default;
    ~PDR2F_ThresholdDistance() override = default;

    /// Numero de vertices em que as duas rotulacoes diferem.
    double distance(const BRKGA::Chromosome& v1,
                    const BRKGA::Chromosome& v2) override
    {
        const std::size_t n = v1.size() < v2.size() ? v1.size() : v2.size();

        unsigned different = 0;
        for(std::size_t i = 0; i < n; ++i)
            if(threshold_label(v1[i]) != threshold_label(v2[i])) ++different;

        return static_cast<double>(different);
    }

    /// Trocar key1 por key2 muda o rotulo daquele vertice?
    bool affectSolution(const BRKGA::Chromosome::value_type key1,
                        const BRKGA::Chromosome::value_type key2) override
    {
        return threshold_label(key1) != threshold_label(key2);
    }

    /// Versao em bloco: basta uma chave do bloco mudar de quartil.
    bool affectSolution(BRKGA::Chromosome::const_iterator v1_begin,
                        BRKGA::Chromosome::const_iterator v2_begin,
                        const std::size_t block_size) override
    {
        for(std::size_t i = 0; i < block_size; ++i, ++v1_begin, ++v2_begin)
            if(threshold_label(*v1_begin) != threshold_label(*v2_begin))
                return true;
        return false;
    }
};

#endif
