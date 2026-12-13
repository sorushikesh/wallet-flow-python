"""Clients for outside services. No Flask here: the extensions package wires them into the app."""

from wallet_flow.clients.wallet_provider import WalletProvider

__all__ = ["WalletProvider"]
