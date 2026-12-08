/*******************************************************************************
 * pdr2f_brkga_decoder.hpp: adaptador dos decodificadores para a API
 * BRKGA-MP-IPR, que exige o metodo decode(chromosome, rewrite).
 *
 * O parametro rewrite e' ignorado: as chaves nunca sao reescritas com a
 * solucao construida, o que preserva o funcionamento do IPR (Andrade et al.,
 * 2021). O estado do objeto e' somente de leitura, de modo que decode() pode
 * ser chamado em paralelo, e a decodificacao e' deterministica.
 ******************************************************************************/

#ifndef PDR2F_BRKGA_DECODER_HPP_
#define PDR2F_BRKGA_DECODER_HPP_

#include "decoders/pdr2f_perm_decoder.hpp"
#include "decoders/pdr2f_threshold_decoder.hpp"
#include "pdr2f/pdr2f_instance.hpp"

#include <stdexcept>
#include <string>
#include <vector>

class PDR2F_BrkgaDecoder {
public:
    enum class Kind { THRESHOLD, PERMUTATION };

    static Kind kind_from_name(const std::string& name) {
        if(name == "threshold")   return Kind::THRESHOLD;
        if(name == "permutation") return Kind::PERMUTATION;
        throw std::runtime_error(
            "decodificador desconhecido: '" + name
            + "' (use 'threshold' ou 'permutation')");
    }

    static const char* name_of(Kind kind) {
        return kind == Kind::THRESHOLD ? "threshold" : "permutation";
    }

    PDR2F_BrkgaDecoder(const PDR2F_Instance& instance_reference,
                       Kind decoder_kind,
                       bool use_reduction):
        instance(instance_reference),
        kind(decoder_kind),
        reduction(use_reduction)
    {}

    /// Constroi a solucao completa (rotulos e peso) a partir das chaves.
    PDR2F_Solution solution(const std::vector<double>& chromosome) const {
        return kind == Kind::THRESHOLD
             ? decode_threshold(instance, chromosome, reduction)
             : decode_permutation(instance, chromosome, reduction);
    }

    /// A interface que a API consome. Devolve apenas o peso.
    double decode(std::vector<double>& chromosome, bool ) const {
        return static_cast<double>(solution(chromosome).weight);
    }

    Kind decoder_kind() const { return kind; }
    bool uses_reduction() const { return reduction; }

private:
    const PDR2F_Instance& instance;
    Kind kind;
    bool reduction;
};

#endif
