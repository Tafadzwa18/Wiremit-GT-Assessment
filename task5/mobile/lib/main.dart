import 'package:flutter/material.dart';

import 'api.dart';

void main() => runApp(const WiremitApp());

const _green = Color(0xFF3FAE49);
const _statuses = ['PENDING', 'PAID', 'FAILED', 'CANCELLED'];

class WiremitApp extends StatelessWidget {
  const WiremitApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Wiremit',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(colorSchemeSeed: _green, useMaterial3: true),
      home: TransfersScreen(api: WiremitApi()),
    );
  }
}

class TransfersScreen extends StatefulWidget {
  const TransfersScreen({super.key, required this.api});
  final WiremitApi api;

  @override
  State<TransfersScreen> createState() => _TransfersScreenState();
}

class _TransfersScreenState extends State<TransfersScreen> {
  List<Customer> _customers = [];
  Customer? _customer;
  String? _statusFilter;
  List<Transfer> _transfers = [];
  bool _loading = true;
  String? _error;

  WiremitApi get api => widget.api;

  @override
  void initState() {
    super.initState();
    _loadCustomers();
  }

  Future<void> _loadCustomers() async {
    try {
      final list = await api.customers();
      setState(() {
        _customers = list;
        _customer = list.isEmpty ? null : list.first;
      });
      await _loadTransfers();
    } on ApiException catch (e) {
      setState(() {
        _error = e.message;
        _loading = false;
      });
    }
  }

  Future<void> _loadTransfers() async {
    final customer = _customer;
    if (customer == null) return;
    setState(() => _loading = true);
    try {
      final list = await api.transfers(customer.id, status: _statusFilter);
      setState(() {
        _transfers = list;
        _error = null;
      });
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } finally {
      setState(() => _loading = false);
    }
  }

  Future<void> _cancel(Transfer t) async {
    try {
      await api.cancel(t.id);
      _toast('Transfer #${t.id} cancelled');
    } on ApiException catch (e) {
      _toast(e.message); // e.g. 409: "... only PENDING transfers can be cancelled."
    }
    await _loadTransfers();
  }

  void _toast(String message) =>
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));

  Future<void> _openSendSheet() async {
    final customer = _customer;
    if (customer == null) return;
    final created = await showModalBottomSheet<Transfer>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => SendMoneySheet(api: api, customer: customer),
    );
    if (created != null) {
      _toast('Transfer #${created.id} created: total \$${created.total}');
      await _loadTransfers();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Wiremit transfers'),
        actions: [
          if (_customers.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(right: 12),
              child: DropdownButton<Customer>(
                value: _customer,
                underline: const SizedBox(),
                items: [
                  for (final c in _customers) DropdownMenuItem(value: c, child: Text(c.fullName)),
                ],
                onChanged: (c) {
                  setState(() => _customer = c);
                  _loadTransfers();
                },
              ),
            ),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _customer == null ? null : _openSendSheet,
        icon: const Icon(Icons.send),
        label: const Text('Send money'),
      ),
      body: Column(
        children: [
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            child: Row(
              children: [
                for (final s in [null, ..._statuses])
                  Padding(
                    padding: const EdgeInsets.only(right: 6),
                    child: ChoiceChip(
                      label: Text(s ?? 'All'),
                      selected: _statusFilter == s,
                      onSelected: (_) {
                        setState(() => _statusFilter = s);
                        _loadTransfers();
                      },
                    ),
                  ),
              ],
            ),
          ),
          if (_error != null)
            Padding(
              padding: const EdgeInsets.all(12),
              child: Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
            ),
          if (_loading) const LinearProgressIndicator(),
          Expanded(
            child: RefreshIndicator(
              onRefresh: _loadTransfers,
              child: _transfers.isEmpty && !_loading
                  ? ListView(children: const [
                      Padding(
                        padding: EdgeInsets.all(32),
                        child: Center(child: Text('No transfers yet.')),
                      ),
                    ])
                  : ListView.separated(
                      padding: const EdgeInsets.only(bottom: 96),
                      itemCount: _transfers.length,
                      separatorBuilder: (_, __) => const Divider(height: 1),
                      itemBuilder: (_, i) => _TransferTile(
                        transfer: _transfers[i],
                        onCancel: () => _cancel(_transfers[i]),
                      ),
                    ),
            ),
          ),
        ],
      ),
    );
  }
}

class _TransferTile extends StatelessWidget {
  const _TransferTile({required this.transfer, required this.onCancel});
  final Transfer transfer;
  final VoidCallback onCancel;

  @override
  Widget build(BuildContext context) {
    final t = transfer;
    final d = t.createdAt;
    final when = '${d.year}-${_two(d.month)}-${_two(d.day)} ${_two(d.hour)}:${_two(d.minute)}';
    return ListTile(
      title: Text('#${t.id} · ${t.recipientName}'),
      subtitle: Text('\$${t.amount} + \$${t.fee} fee · $when'),
      trailing: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        crossAxisAlignment: CrossAxisAlignment.end,
        children: [
          Text('\$${t.total}', style: const TextStyle(fontWeight: FontWeight.bold)),
          const SizedBox(height: 4),
          t.status == 'PENDING'
              ? InkWell(
                  onTap: onCancel,
                  child: const Text('PENDING · Cancel',
                      style: TextStyle(color: Colors.red, fontSize: 12)),
                )
              : _StatusBadge(t.status),
        ],
      ),
    );
  }

  static String _two(int n) => n.toString().padLeft(2, '0');
}

class _StatusBadge extends StatelessWidget {
  const _StatusBadge(this.status);
  final String status;

  @override
  Widget build(BuildContext context) {
    final color = switch (status) {
      'PAID' => Colors.green,
      'FAILED' => Colors.red,
      'PENDING' => Colors.orange,
      _ => Colors.grey,
    };
    return Text(status, style: TextStyle(color: color, fontSize: 12, fontWeight: FontWeight.w600));
  }
}

class SendMoneySheet extends StatefulWidget {
  const SendMoneySheet({super.key, required this.api, required this.customer});
  final WiremitApi api;
  final Customer customer;

  @override
  State<SendMoneySheet> createState() => _SendMoneySheetState();
}

class _SendMoneySheetState extends State<SendMoneySheet> {
  final _amount = TextEditingController();
  List<Recipient> _recipients = [];
  Recipient? _recipient;
  bool _busy = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    widget.api.recipients(widget.customer.id).then((list) {
      if (!mounted) return;
      setState(() {
        _recipients = list;
        _recipient = list.isEmpty ? null : list.first;
      });
    }).catchError((Object e) {
      if (mounted) setState(() => _error = e.toString());
    });
  }

  @override
  void dispose() {
    _amount.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final recipient = _recipient;
    if (recipient == null) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      // The API is the single source of truth for validation (range, decimals).
      final t = await widget.api
          .createTransfer(widget.customer.id, recipient.id, _amount.text.trim());
      if (mounted) Navigator.pop(context, t);
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.fromLTRB(20, 0, 20, 20 + MediaQuery.of(context).viewInsets.bottom),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text('Send money as ${widget.customer.fullName}',
              style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 16),
          DropdownButtonFormField<Recipient>(
            // Rebuilt once the recipients arrive, so the first one is preselected.
            key: ValueKey(_recipients.length),
            initialValue: _recipient,
            decoration: const InputDecoration(labelText: 'Recipient', border: OutlineInputBorder()),
            items: [
              for (final r in _recipients) DropdownMenuItem(value: r, child: Text(r.fullName)),
            ],
            onChanged: (r) => setState(() => _recipient = r),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _amount,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: const InputDecoration(
              labelText: 'Amount (USD)',
              hintText: '10.00 – 1,000.00',
              helperText: 'Fee: 3% of the amount, minimum \$2.00',
              border: OutlineInputBorder(),
            ),
            onSubmitted: (_) => _submit(),
          ),
          if (_error != null) ...[
            const SizedBox(height: 12),
            Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
          ],
          const SizedBox(height: 16),
          FilledButton(
            onPressed: _busy || _recipient == null ? null : _submit,
            child: Text(_busy ? 'Sending…' : 'Send transfer'),
          ),
        ],
      ),
    );
  }
}
