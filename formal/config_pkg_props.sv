// Propriedades do config_pkg, verificadas na netlist Verilog que o GHDL sintetiza do config_pkg_tb com o
// config_pkg da lista de fontes (o padrão ou uma variante que o substitui). Os defines dizem a variante provada:
// RV64 (1 para RV64), RVE (1 para a base E) e ADDR (ADDR_BITS). As relações entre XLEN, NUM_REGS, REG_BITS e
// ADDR_BITS, o comprimento dos subtipos e o mapa de memória valem para a variante, e o check_isa aceitou a
// configuração (o_isa_ok em '1').
`ifndef RV64
`define RV64 0
`endif
`ifndef RVE
`define RVE 0
`endif
`ifndef ADDR
`define ADDR 32
`endif
module props (input clk);
  localparam XL  = `RV64 ? 64 : 32;
  localparam RB  = `RVE ? 4 : 5;
  localparam AB  = `ADDR;

  wire [7:0] xlen, reg_bits, num_regs, addr_bits, word_len, reg_len, addr_len, map_len;
  wire rv64, rve, has_multiplication, cap_counters, has_sscof, isa_ok;
  wire mem_l1i, instr_on_bus, data_on_bus, mem_l1d;
  wire [AB:0] boot_end, instr_base, instr_end, data_base, data_end;
  wire [127:0] isa;

  config_pkg_tb dut (.o_xlen(xlen), .o_reg_bits(reg_bits), .o_num_regs(num_regs), .o_addr_bits(addr_bits),
    .o_word_len(word_len), .o_reg_len(reg_len), .o_addr_len(addr_len), .o_map_len(map_len),
    .o_rv64(rv64), .o_rve(rve), .o_has_multiplication(has_multiplication), .o_cap_counters(cap_counters),
    .o_has_sscof(has_sscof), .o_isa_ok(isa_ok), .o_mem_l1i(mem_l1i), .o_instr_on_bus(instr_on_bus),
    .o_data_on_bus(data_on_bus), .o_mem_l1d(mem_l1d), .o_boot_end(boot_end), .o_instr_base(instr_base), .o_instr_end(instr_end),
    .o_data_base(data_base), .o_data_end(data_end),
    .o_isa(isa));

  always @(posedge clk) begin
    // 1. A base escolhe a largura da palavra e a do índice de registrador.
    assert (rv64 == `RV64);
    assert (rve == `RVE);
    assert (xlen == XL);
    assert (reg_bits == RB);
    assert (num_regs == (8'd1 << RB));
    // 2. Os subtipos têm a largura das constantes.
    assert (word_len == xlen);
    assert (reg_len == reg_bits);
    assert (addr_len == AB);
    assert (map_len == AB + 1);
    assert (addr_bits == AB);
    // 3. O endereço físico não passa de XLEN bits.
    assert (AB <= xlen);
    // 4. O mapa é crescente e cabe em 2**ADDR_BITS: BOOT_MEMORY, instruções e dados, nessa ordem e sem vazio.
    assert (boot_end <= instr_base && instr_base < instr_end);
    assert (instr_end <= data_base && data_base < data_end);
    assert (data_end <= {1'b1, {AB{1'b0}}});
    // 5. O check_isa aceitou, e o nome da ISA começa com a base.
    assert (isa_ok);
    assert (isa[127:96] == (`RV64 ? "rv64" : "rv32"));
    // 6. No padrão não há multiplicação, caches nem barramento, e a regra estrita de cache vale.
    assert (!has_multiplication);
    assert (!cap_counters && !has_sscof);
    assert (!mem_l1i || instr_on_bus);
    assert (!mem_l1d || data_on_bus);
  end
endmodule
