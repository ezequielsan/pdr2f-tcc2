/*******************************************************************************
 * brkga_compat.hpp: compatibilidade da API BRKGA-MP-IPR com o GCC anterior
 * a versao 13.
 *
 * A API imprime duracoes de std::chrono com o operator<<, que a libstdc++ so'
 * fornece a partir do GCC 13. Este arquivo define o operador e o importa para
 * o namespace BRKGA. Em GCC 13 ou superior, e em clang, nao tem efeito.
 * Deve ser incluido antes de brkga_mp_ipr.hpp.
 ******************************************************************************/

#ifndef BRKGA_COMPAT_HPP_
#define BRKGA_COMPAT_HPP_

#include <chrono>
#include <ostream>
#include <version>

#if !defined(__clang__) \
    && (!defined(__cpp_lib_chrono) || __cpp_lib_chrono < 201907L)

/// Mesmo formato que a API usa na sua versao para clang: o valor e um "s".
template <class Rep, class Period>
inline std::ostream& operator<<(std::ostream& os,
                                const std::chrono::duration<Rep, Period>& dur)
{
    os << dur.count() << "s";
    return os;
}

namespace BRKGA { using ::operator<<; }

#endif

#endif
