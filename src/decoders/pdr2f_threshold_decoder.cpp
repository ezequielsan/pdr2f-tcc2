#include "decoders/pdr2f_threshold_decoder.hpp"

#include "pdr2f/pdr2f_reduction.hpp"

#include <numeric>
#include <stdexcept>
#include <utility>

void repair_threshold(const PDR2F_Instance& instance, std::vector<unsigned>& f)
{
    const unsigned n = instance.num_nodes;

    std::vector<unsigned> num_prot(n, 0);
    for(unsigned v = 0; v < n; ++v) {
        if(f[v] < 2) continue;
        for(const unsigned u : instance.adj[v]) ++num_prot[u];
    }

    for(unsigned v = 0; v < n; ++v) {
        if(f[v] != 0 || num_prot[v] > 0) continue;

        if(instance.degree(v) > 3) {
            f[v] = 3;
            for(const unsigned u : instance.adj[v]) ++num_prot[u];
        } else {
            f[v] = 1;
        }
    }

    for(unsigned v = 0; v < n; ++v) {
        if(f[v] != 2) continue;

        unsigned exclusive = 0;
        for(const unsigned w : instance.adj[v])
            if(f[w] == 0 && num_prot[w] == 1) ++exclusive;

        if(exclusive > 1) f[v] = 3;
    }
}

PDR2F_Solution decode_threshold(const PDR2F_Instance& instance,
                                const std::vector<double>& keys,
                                bool apply_reduction)
{
    const unsigned n = instance.num_nodes;

    if(keys.size() != n)
        throw std::runtime_error("o cromossomo deve ter num_nodes chaves");

    std::vector<unsigned> f(n);
    for(unsigned v = 0; v < n; ++v) f[v] = threshold_label(keys[v]);

    repair_threshold(instance, f);

    if(apply_reduction) reduce_pass(instance, f);

    const unsigned total = std::accumulate(f.begin(), f.end(), 0u);
    return PDR2F_Solution{total, std::move(f)};
}
