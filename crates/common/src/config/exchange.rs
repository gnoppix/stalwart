/*
 * SPDX-FileCopyrightText: 2020 Stalwart Labs LLC <hello@stalw.art>
 *
 * SPDX-License-Identifier: AGPL-3.0-only
 */

use registry::{
    schema::{enums::EwsVersion, structs::Exchange},
    types::ipmask::IpAddrOrMask,
};
use std::{net::IpAddr, str::FromStr, time::Duration};
use store::registry::bootstrap::Bootstrap;
use utils::failed;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ExchangeEndpoint {
    Ews,
    ActiveSync,
    Mapi,
    OfflineAddressBook,
}

#[derive(Debug, Clone)]
pub struct ExchangeConfig {
    pub enabled: bool,
    pub ews_version: EwsVersion,
    pub max_request_size: usize,
    pub max_devices: usize,
    pub max_heartbeat: Duration,
    pub max_object_size: usize,
    /// Client networks allowed to reach Exchange protocol endpoints
    /// (EWS, EAS, MAPI, OAB). Empty means no restriction (default behaviour).
    pub allowed_networks: Vec<IpAddrOrMask>,
}

impl ExchangeConfig {
    pub async fn parse(bp: &mut Bootstrap) -> Self {
        let mut cfg = Self::from(bp.setting_infallible::<Exchange>().await);
        // GNOPPIX_MAIL_EXCHANGE_ALLOWED_NETWORKS: comma-separated list of IP addresses
        // or CIDR networks allowed to reach Exchange protocol endpoints. Unset or empty
        // imposes no restriction. Autodiscover documents are not affected.
        if let Some(value) = std::env::var("GNOPPIX_MAIL_EXCHANGE_ALLOWED_NETWORKS")
            .ok()
            .filter(|value| !value.trim().is_empty())
        {
            for entry in value.split(',').map(str::trim).filter(|e| !e.is_empty()) {
                match IpAddrOrMask::from_str(entry) {
                    Ok(mask) => cfg.allowed_networks.push(mask),
                    Err(_) => failed(&format!(
                        "Invalid GNOPPIX_MAIL_EXCHANGE_ALLOWED_NETWORKS entry {entry:?}: \
                         expected a comma-separated list of IP addresses or CIDR networks."
                    )),
                }
            }
        }
        cfg
    }

    pub fn network_allowed(&self, remote_ip: &IpAddr) -> bool {
        self.allowed_networks.is_empty()
            || self.allowed_networks.iter().any(|mask| mask.matches(remote_ip))
    }

    pub fn endpoint(&self, segment: &str) -> Option<ExchangeEndpoint> {
        if self.enabled {
            hashify::map_ignore_case!(segment.as_bytes(), ExchangeEndpoint,
                "ews" => ExchangeEndpoint::Ews,
                "microsoft-server-activesync" => ExchangeEndpoint::ActiveSync,
                "mapi" => ExchangeEndpoint::Mapi,
                "oab" => ExchangeEndpoint::OfflineAddressBook,
            )
            .copied()
        } else {
            None
        }
    }
}

impl From<Exchange> for ExchangeConfig {
    fn from(exchange: Exchange) -> Self {
        ExchangeConfig {
            enabled: exchange.enable,
            ews_version: exchange.ews_version,
            max_request_size: usize::try_from(exchange.max_request_size).unwrap_or(usize::MAX),
            max_devices: usize::try_from(exchange.max_devices).unwrap_or(usize::MAX),
            max_heartbeat: exchange.max_heartbeat.into_inner(),
            max_object_size: usize::try_from(exchange.max_object_size).unwrap_or(usize::MAX),
            allowed_networks: Vec::new(),
        }
    }
}
