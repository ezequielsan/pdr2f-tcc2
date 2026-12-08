/*******************************************************************************
 * main_complete.cpp: execucao do BRKGA-MP ou do BRKGA-MP-IPR no PDR2F, com
 * saida em CSV.
 *
 * Uso:
 *   ./main_complete --config <arq> --seed <n> --instance <arq>
 *                   --decoder <threshold|permutation>
 *                   [--maxtime <s>] [--generations <n>] [--target <peso>]
 *                   [--convlog <arq>] [--warmstart <n>]
 *                   [--no-reduction] [--threads <n>] [--quiet] [--header]
 *
 *   --maxtime      tempo maximo em segundos (padrao: 600)
 *   --generations  limite de geracoes (0 = apenas tempo)
 *   --target       para ao atingir este peso (0 = sem alvo)
 *   --convlog      grava a curva de convergencia: uma linha a cada melhora
 *   --warmstart    numero de solucoes gulosas na populacao inicial
 *   --no-reduction desliga a busca local de reducao
 *   --header       imprime apenas o cabecalho do CSV
 *
 * O algoritmo e' definido pelo arquivo de configuracao: ipr_interval = 0
 * corresponde ao BRKGA-MP, e qualquer outro valor ao BRKGA-MP-IPR. A ultima
 * linha da saida padrao e' a linha de CSV.
 ******************************************************************************/

#include "decoders/pdr2f_brkga_decoder.hpp"
#include "distances/pdr2f_distance.hpp"
#include "heuristics/greedy_pdr2f.hpp"
#include "pdr2f/pdr2f_encoding.hpp"
#include "pdr2f/pdr2f_feasibility.hpp"
#include "pdr2f/pdr2f_instance.hpp"

#include <algorithm>
#include <chrono>
#include <exception>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <memory>
#include <set>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

using BRKGA::operator<<;

namespace {

const char* const CSV_HEADER =
    "Instance,Class,NumNodes,NumEdges,Algorithm,Decoder,Reduction,Seed,"
    "Weight,Feasible,TimeLimit,WarmStart,InitialWeight,"
    "Generations,LastUpdateGeneration,TotalTime,LastUpdateTime,"
    "LargestIterationOffset,StalledIterations,"
    "IPRTime,IPRCalls,IPRHomogenities,IPRBestImprovements,"
    "IPREliteImprovements,Exchanges,Shakes,Resets,Target,StopReason";

/// Tempo maximo padrao de uma execucao, em segundos.
constexpr unsigned PROTOCOL_TIME_LIMIT = 600;

/// Nome da instancia sem diretorio nem extensao.
std::string instance_name(const std::string& path) {
    const std::size_t slash = path.find_last_of("/\\");
    std::string name = (slash == std::string::npos) ? path
                                                    : path.substr(slash + 1);
    if(name.size() > 4 && name.compare(name.size() - 4, 4, ".txt") == 0)
        name.erase(name.size() - 4);
    return name;
}

/// Classe da instancia: o nome do diretorio que a contem.
std::string instance_class(const std::string& path) {
    const std::size_t last = path.find_last_of("/\\");
    if(last == std::string::npos) return "?";
    const std::size_t prev = path.find_last_of("/\\", last - 1);
    return (prev == std::string::npos) ? path.substr(0, last)
                                       : path.substr(prev + 1, last - prev - 1);
}

std::map<std::string, std::string> parse_arguments(int argc, char* argv[]) {
    std::map<std::string, std::string> args;

    for(int i = 1; i < argc; ++i) {
        std::string key = argv[i];
        if(key.rfind("--", 0) != 0)
            throw std::runtime_error("argumento inesperado: " + key);
        key.erase(0, 2);

        if(key == "no-reduction" || key == "quiet" || key == "header") {
            args[key] = "1";
            continue;
        }
        if(i + 1 >= argc)
            throw std::runtime_error("a opcao --" + key + " exige um valor");
        args[key] = argv[++i];
    }
    return args;
}

const std::string& get_required(const std::map<std::string, std::string>& args,
                                const std::string& key)
{
    const auto it = args.find(key);
    if(it == args.end())
        throw std::runtime_error("a opcao --" + key + " e' obrigatoria");
    return it->second;
}

std::string get_optional(const std::map<std::string, std::string>& args,
                         const std::string& key,
                         const std::string& fallback)
{
    const auto it = args.find(key);
    return (it == args.end()) ? fallback : it->second;
}

}

int main(int argc, char* argv[]) try {
    const auto args = parse_arguments(argc, argv);

    if(args.count("header")) {
        std::cout << CSV_HEADER << '\n';
        return 0;
    }
    if(args.empty()) {
        std::cerr << "Uso: " << argv[0]
                  << " --config <arq> --seed <n> --instance <arq>"
                     " --decoder <threshold|permutation>\n"
                     "     [--maxtime <s>] [--generations <n>] [--target <peso>]"
                     " [--convlog <arq>]\n"
                     "     [--warmstart <n>] [--no-reduction]\n"
                     "     [--threads <n>] [--quiet] [--header]\n";
        return 1;
    }

    const std::string config_file   = get_required(args, "config");
    const std::string instance_file = get_required(args, "instance");
    const unsigned seed =
        static_cast<unsigned>(std::stoul(get_required(args, "seed")));
    const auto decoder_kind =
        PDR2F_BrkgaDecoder::kind_from_name(get_required(args, "decoder"));

    const unsigned generations =
        static_cast<unsigned>(std::stoul(get_optional(args, "generations", "0")));
    const unsigned target =
        static_cast<unsigned>(std::stoul(get_optional(args, "target", "0")));
    const std::string convlog = get_optional(args, "convlog", "");
    const unsigned warm_start =
        static_cast<unsigned>(std::stoul(get_optional(args, "warmstart", "0")));
    const unsigned num_threads =
        static_cast<unsigned>(std::stoul(get_optional(args, "threads", "1")));
    const bool reduction = !args.count("no-reduction");
    const bool quiet     = args.count("quiet") > 0;

    std::ostringstream sink;
    std::ostream& log = quiet ? static_cast<std::ostream&>(sink)
                              : static_cast<std::ostream&>(std::cout);

    const PDR2F_Instance instance(instance_file);

    const unsigned max_time = args.count("maxtime")
        ? static_cast<unsigned>(std::stoul(args.at("maxtime")))
        : PROTOCOL_TIME_LIMIT;

    PDR2F_BrkgaDecoder decoder(instance, decoder_kind, reduction);

    log << "Instancia: " << instance_name(instance_file)
        << " (" << instance_class(instance_file) << ")"
        << " | n = " << instance.num_nodes
        << " | m = " << instance.num_edges << '\n'
        << "Limite de tempo: " << max_time << " s"
        << (args.count("maxtime") ? " (da linha de comando)"
                                  : " (padrao do protocolo)") << '\n';
    if(target > 0)
        log << "Alvo: para ao atingir peso " << target << '\n';

    auto [brkga_params, control_params] =
        BRKGA::readConfiguration(config_file, log);

    if(brkga_params.bias_type == BRKGA::BiasFunctionType::CUSTOM)
        throw std::runtime_error(
            "bias_type CUSTOM exige setBiasCustomFunction(), que este main nao"
            " chama; use uma das funcoes embutidas");

    if(brkga_params.pr_distance_function_type
           == BRKGA::PathRelinking::DistanceFunctionType::CUSTOM) {
        brkga_params.pr_distance_function =
            std::make_shared<PDR2F_ThresholdDistance>();
        log << "Funcao de distancia CUSTOM atribuida: Hamming sobre os 4"
               " rotulos.\n";
    }

    const bool is_threshold =
        decoder_kind == PDR2F_BrkgaDecoder::Kind::THRESHOLD;

    if(control_params.ipr_interval > 0) {
        const bool pr_ok = is_threshold
            ? brkga_params.pr_type == BRKGA::PathRelinking::Type::DIRECT
            : brkga_params.pr_type == BRKGA::PathRelinking::Type::PERMUTATION;
        const bool dist_ok = is_threshold
            ? brkga_params.pr_distance_function_type
                  == BRKGA::PathRelinking::DistanceFunctionType::CUSTOM
            : brkga_params.pr_distance_function_type
                  == BRKGA::PathRelinking::DistanceFunctionType::KENDALLTAU;

        if(!pr_ok || !dist_ok)
            std::cerr << "AVISO: IPR incoerente com o decodificador '"
                      << PDR2F_BrkgaDecoder::name_of(decoder_kind)
                      << "': esperado "
                      << (is_threshold ? "DIRECT + CUSTOM"
                                       : "PERMUTATION + KENDALLTAU")
                      << ", config traz " << brkga_params.pr_type << " + "
                      << brkga_params.pr_distance_function_type << ".\n";
    }

    constexpr unsigned API_MARGIN = 60;
    control_params.maximum_running_time =
        std::chrono::seconds{max_time + API_MARGIN};

    const std::string algorithm_name =
        (control_params.ipr_interval == 0) ? "brkga-mp" : "brkga-mp-ipr";

    BRKGA::BRKGA_MP_IPR<PDR2F_BrkgaDecoder> algorithm(
        decoder, BRKGA::Sense::MINIMIZE, seed,
        instance.num_nodes, brkga_params, num_threads
    );

    unsigned initial_weight = 0;

    if(warm_start > 0) {
        std::mt19937 rng(seed);

        std::set<std::vector<unsigned>> distinct;
        std::vector<BRKGA::Chromosome> chromosomes;

        for(unsigned i = 0; i < warm_start * 4 && chromosomes.size() < warm_start;
            ++i)
        {
            const PDR2F_Solution greedy = greedy_pdr2f(instance, rng);
            if(!distinct.insert(greedy.labels).second) continue;

            chromosomes.push_back(is_threshold
                ? encode_threshold(greedy.labels, rng)
                : encode_permutation(greedy.labels, rng));
        }

        algorithm.setInitialPopulation(chromosomes);

        for(const auto& chromosome : chromosomes) {
            const unsigned w = decoder.solution(chromosome).weight;
            if(initial_weight == 0 || w < initial_weight) initial_weight = w;
        }

        log << "Warm start: " << chromosomes.size() << " solucoes distintas"
               " injetadas, melhor peso decodificado = " << initial_weight
            << '\n';
    }

    using WallClock = std::chrono::system_clock;
    using SteadyClock = std::chrono::steady_clock;
    const auto to_seconds = [](auto d) {
        return std::chrono::duration<double>(d).count();
    };
    double wall_start = 0.0;
    double last_elapsed = 0.0;

    const auto start_clock = [&]() {
        const SteadyClock::time_point steady_ref = SteadyClock::now();
        double best = -1e300;
        for(int i = 0; i < 50; ++i) {
            const double wall = to_seconds(WallClock::now().time_since_epoch());
            const double since_ref = to_seconds(SteadyClock::now() - steady_ref);
            best = std::max(best, wall - since_ref);
            std::this_thread::sleep_for(std::chrono::milliseconds{10});
        }
        wall_start = best + to_seconds(SteadyClock::now() - steady_ref);
        last_elapsed = 0.0;
    };

    const auto elapsed = [&]() {
        const double t =
            to_seconds(WallClock::now().time_since_epoch()) - wall_start;
        last_elapsed = std::max(last_elapsed, t);
        return last_elapsed;
    };

    algorithm.setStoppingCriteria(
        [&elapsed, generations, max_time](const BRKGA::AlgorithmStatus& status) {
            const double t = elapsed();
            if(t >= static_cast<double>(max_time) ||
               (generations > 0 && status.current_iteration >= generations))
                return true;

            const double remaining =
                std::max(1.0, static_cast<double>(max_time) - t);
            const_cast<BRKGA::AlgorithmStatus&>(status).current_time =
                std::chrono::duration<double>(
                    static_cast<double>(max_time + API_MARGIN) - remaining);
            return false;
        }
    );

    struct Improvement {
        unsigned generation;
        double time;
        double weight;
    };
    std::vector<Improvement> convergence;

    algorithm.addNewSolutionObserver(
        [&](const BRKGA::AlgorithmStatus& status) {
            convergence.push_back({
                static_cast<unsigned>(status.last_update_iteration),
                elapsed(),
                status.best_fitness
            });

            if(!quiet)
                std::cout << "* melhora: geracao " << status.current_iteration
                          << " | peso " << status.best_fitness
                          << " | " << elapsed() << " s\n";

            const bool reached = target > 0 && status.best_fitness <= target + 0.5;
            return !reached;
        }
    );

    start_clock();
    const BRKGA::AlgorithmStatus status =
        algorithm.run(control_params, quiet ? nullptr : &std::cout);
    const double total_time = elapsed();

    const double last_update_time =
        convergence.empty() ? 0.0 : convergence.back().time;

    const PDR2F_Solution best = decoder.solution(status.best_chromosome);
    const PDR2F_Violation violation = check_feasibility(instance, best.labels);
    const bool feasible = violation.kind == PDR2F_Violation::NONE;

    const unsigned api_weight =
        static_cast<unsigned>(status.best_fitness + 0.5);

    if(!feasible)
        std::cerr << "ERRO: melhor solucao INVIAVEL -- "
                  << violation_text(violation) << '\n';
    if(best.weight != api_weight)
        std::cerr << "ERRO: peso recalculado (" << best.weight
                  << ") difere do fitness da API (" << status.best_fitness
                  << ")\n";

    std::string stop_reason = "time";
    if(target > 0 && best.weight <= target)
        stop_reason = "target";
    else if(generations > 0 && status.current_iteration >= generations)
        stop_reason = "generations";
    else if(control_params.stall_offset > 0 &&
            status.stalled_iterations >= control_params.stall_offset)
        stop_reason = "stall";

    const bool below_target = target > 0 && best.weight < target;
    if(below_target)
        std::cerr << "ERRO: peso " << best.weight << " ABAIXO do alvo "
                  << target << " -- alvo ou solucao incorretos\n";

    if(!convlog.empty()) {
        std::ofstream out(convlog);
        if(!out)
            throw std::runtime_error("nao foi possivel gravar " + convlog);
        out << std::fixed << std::setprecision(4)
            << "Instance,Algorithm,Seed,Event,Generation,Time,Weight\n";
        for(const auto& imp : convergence)
            out << instance_name(instance_file) << ',' << algorithm_name << ','
                << seed << ",improvement," << imp.generation << ','
                << imp.time << ',' << static_cast<unsigned>(imp.weight + 0.5)
                << '\n';
        out << instance_name(instance_file) << ',' << algorithm_name << ','
            << seed << ",end," << status.current_iteration << ','
            << total_time << ',' << best.weight << '\n';
    }

    if(!quiet) std::cout << '\n';

    std::cout << std::fixed << std::setprecision(4)
              << instance_name(instance_file) << ','
              << instance_class(instance_file) << ','
              << instance.num_nodes << ','
              << instance.num_edges << ','
              << algorithm_name << ','
              << PDR2F_BrkgaDecoder::name_of(decoder_kind) << ','
              << (reduction ? "yes" : "no") << ','
              << seed << ','
              << best.weight << ','
              << (feasible ? "yes" : "NO") << ','
              << max_time << ','
              << warm_start << ','
              << initial_weight << ','
              << status.current_iteration << ','
              << status.last_update_iteration << ','
              << total_time << ','
              << last_update_time << ','
              << status.largest_iteration_offset << ','
              << status.stalled_iterations << ','
              << status.path_relink_time.count() << ','
              << status.num_path_relink_calls << ','
              << status.num_homogenities << ','
              << status.num_best_improvements << ','
              << status.num_elite_improvements << ','
              << status.num_exchanges << ','
              << status.num_shakes << ','
              << status.num_resets << ','
              << target << ','
              << stop_reason << '\n';

    return (feasible && best.weight == api_weight && !below_target) ? 0 : 2;
}
catch(const std::exception& e) {
    std::cerr << "ERRO: " << e.what() << '\n';
    return 1;
}
