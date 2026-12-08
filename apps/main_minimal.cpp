/*******************************************************************************
 * main_minimal.cpp: programa minimo que executa o BRKGA-MP ou o BRKGA-MP-IPR
 * no PDR2F.
 *
 * Uso:
 *   ./main_minimal <semente> <config> <tempo-max-s> <instancia> <decodificador>
 *                  [<geracoes>]
 *
 *   <decodificador>  threshold | permutation
 *   <geracoes>       limite de geracoes, combinado com o limite de tempo
 *
 * Exemplo:
 *   ./main_minimal 0 configs/brkga-mp/dev_threshold.conf 60 \
 *                  instances/random/100_1.txt threshold 100
 ******************************************************************************/

#include "decoders/pdr2f_brkga_decoder.hpp"
#include "distances/pdr2f_distance.hpp"
#include "pdr2f/pdr2f_feasibility.hpp"
#include "pdr2f/pdr2f_instance.hpp"

#include <chrono>
#include <cstdlib>
#include <exception>
#include <iostream>
#include <memory>
#include <string>

using BRKGA::operator<<;

int main(int argc, char* argv[]) {
    if(argc < 6 || argc > 7) {
        std::cerr
            << "Uso: " << argv[0]
            << " <semente> <config> <tempo-max-s> <instancia> <decodificador>"
               " [<geracoes>]\n"
               "     <decodificador> = threshold | permutation\n";
        return 1;
    }

    try {
        const unsigned seed = static_cast<unsigned>(std::stoul(argv[1]));
        const std::string config_file = argv[2];
        const unsigned max_time = static_cast<unsigned>(std::stoul(argv[3]));
        const std::string instance_file = argv[4];
        const auto decoder_kind = PDR2F_BrkgaDecoder::kind_from_name(argv[5]);
        const unsigned generations =
            (argc == 7) ? static_cast<unsigned>(std::stoul(argv[6])) : 0;

        const PDR2F_Instance instance(instance_file);

        std::cout << "Instancia: " << instance_file
                  << " | n = " << instance.num_nodes
                  << " | m = " << instance.num_edges << '\n';

        const bool reduction = true;
        PDR2F_BrkgaDecoder decoder(instance, decoder_kind, reduction);

        auto [brkga_params, control_params] =
            BRKGA::readConfiguration(config_file);

        if(brkga_params.bias_type == BRKGA::BiasFunctionType::CUSTOM) {
            std::cerr << "ERRO: bias_type CUSTOM exige setBiasCustomFunction(),"
                         " que este main nao chama. Use uma das funcoes"
                         " embutidas (CONSTANT, LINEAR, QUADRATIC, CUBIC,"
                         " EXPONENTIAL, LOGINVERSE).\n";
            return 1;
        }

        if(brkga_params.pr_distance_function_type
               == BRKGA::PathRelinking::DistanceFunctionType::CUSTOM) {
            brkga_params.pr_distance_function =
                std::make_shared<PDR2F_ThresholdDistance>();
        }

        if(control_params.ipr_interval > 0) {
            const bool is_threshold =
                decoder_kind == PDR2F_BrkgaDecoder::Kind::THRESHOLD;

            const bool pr_ok = is_threshold
                ? brkga_params.pr_type == BRKGA::PathRelinking::Type::DIRECT
                : brkga_params.pr_type == BRKGA::PathRelinking::Type::PERMUTATION;

            const bool dist_ok = is_threshold
                ? brkga_params.pr_distance_function_type
                      == BRKGA::PathRelinking::DistanceFunctionType::CUSTOM
                : brkga_params.pr_distance_function_type
                      == BRKGA::PathRelinking::DistanceFunctionType::KENDALLTAU;

            if(!pr_ok || !dist_ok) {
                std::cerr << "AVISO: configuracao de IPR incoerente com o"
                             " decodificador '"
                          << PDR2F_BrkgaDecoder::name_of(decoder_kind)
                          << "'. O esperado e' "
                          << (is_threshold ? "DIRECT + CUSTOM"
                                           : "PERMUTATION + KENDALLTAU")
                          << ", e o config traz " << brkga_params.pr_type
                          << " + " << brkga_params.pr_distance_function_type
                          << ".\n";
            }
        }

        control_params.maximum_running_time = std::chrono::seconds{max_time};

        constexpr unsigned NUM_THREADS = 1;

        BRKGA::BRKGA_MP_IPR<PDR2F_BrkgaDecoder> algorithm(
            decoder, BRKGA::Sense::MINIMIZE, seed,
            instance.num_nodes, brkga_params, NUM_THREADS
        );

        if(generations > 0) {
            algorithm.setStoppingCriteria(
                [generations](const BRKGA::AlgorithmStatus& status) {
                    return status.current_iteration >= generations;
                }
            );
        }

        std::cout << "Decodificador: "
                  << PDR2F_BrkgaDecoder::name_of(decoder_kind)
                  << (reduction ? " com busca local de reducao\n"
                                : " sem busca local\n")
                  << "Parada: " << max_time << " s";
        if(generations > 0) std::cout << " OU " << generations << " geracoes";
        std::cout << "\n\nRodando...\n";

        const BRKGA::AlgorithmStatus status =
            algorithm.run(control_params, &std::cout);

        const PDR2F_Solution best = decoder.solution(status.best_chromosome);
        const PDR2F_Violation violation =
            check_feasibility(instance, best.labels);

        std::cout << "\n--------------------------------------------------\n"
                  << "Peso da melhor solucao : " << best.weight << '\n'
                  << "Fitness devolvido pela API: " << status.best_fitness << '\n'
                  << "Viabilidade            : " << violation_text(violation)
                  << '\n'
                  << "Geracoes               : " << status.current_iteration << '\n'
                  << "Ultima melhora         : geracao "
                  << status.last_update_iteration << '\n'
                  << "Tempo total            : " << status.current_time.count()
                  << " s\n"
                  << "Tempo da ultima melhora: "
                  << status.last_update_time.count() << " s\n"
                  << "Chamadas de IPR        : "
                  << status.num_path_relink_calls << '\n'
                  << "Melhoras pelo IPR      : "
                  << status.num_best_improvements << " no melhor, "
                  << status.num_elite_improvements << " na elite\n"
                  << "Homogeneidades no IPR  : " << status.num_homogenities << '\n'
                  << "Trocas de elite        : " << status.num_exchanges << '\n'
                  << "--------------------------------------------------\n";

        if(violation.kind != PDR2F_Violation::NONE) {
            std::cerr << "ERRO: a melhor solucao e' INVIAVEL.\n";
            return 2;
        }
        const unsigned api_weight =
            static_cast<unsigned>(status.best_fitness + 0.5);
        if(best.weight != api_weight) {
            std::cerr << "ERRO: o peso recalculado (" << best.weight
                      << ") difere do fitness da API ("
                      << status.best_fitness << ").\n";
            return 2;
        }
    }
    catch(const std::exception& e) {
        std::cerr << "ERRO: " << e.what() << '\n';
        return 1;
    }

    return 0;
}
