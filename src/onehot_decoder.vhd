-- =============================================================================
-- Decodificador binário para one-hot parametrizável
--
-- Converte um índice binário de largura num_inputs em um vetor one-hot de
-- 2^num_inputs bits, onde apenas o bit correspondente ao valor numérico de
-- i_d vale '1' e todos os demais valem '0'.
--
-- num_inputs vai de 1 a 30: com 31 ou mais, 2 ** num_inputs estoura o integer.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use work.utils_pkg.all;

entity onehot_decoder is
    generic (
        -- Largura do endereço binário de entrada (em bits), de 1 a 30. O subtipo recusa o que passa de 30 antes
        -- de o_d ser declarado, e o zero é recusado pelo assert da arquitetura.
        num_inputs : natural range 0 to 30 := 3
    );
    port (
        -- Endereço binário de entrada.
        i_d : in    std_logic_vector((num_inputs - 1) downto 0);
        -- Vetor one-hot decodificado de saída (2^num_inputs bits).
        o_d : out   std_logic_vector(((2 ** num_inputs) - 1) downto 0)
    );
end entity onehot_decoder;

architecture rtl of onehot_decoder is

    -- Sinal para as entradas e suas versões invertidas
    signal not_d : std_logic_vector((num_inputs - 1) downto 0);

begin

    assert num_inputs >= 1
        report "onehot_decoder: num_inputs deve ser no mínimo 1"
        severity failure;

    -- Gera as versões invertidas de cada bit de entrada
    not_d <= not i_d;

    -- Para cada saída 'i', cria uma porta AND

    gen_decoder : for i in 0 to ((2 ** num_inputs) - 1) generate

        -- Sinal temporário para a saída da porta AND
        signal and_gate_out : std_logic_vector(num_inputs - 1 downto 0);

    begin

        -- Lógica para cada bit do AND:

        gen_and_inputs : for j in 0 to (num_inputs - 1) generate
            and_gate_out(j) <= i_d(j) when (((i / (2 ** j)) mod 2) = 1) else not_d(j);
        end generate gen_and_inputs;

        -- A saída do decoder é a redução AND, em árvore, dos bits selecionados
        o_d(i) <= reduce_and(and_gate_out);

    end generate gen_decoder;

end architecture rtl;
